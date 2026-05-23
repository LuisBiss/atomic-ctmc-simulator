# Guia do Serviço CTMC/Gillespie

Este documento explica o serviço local de simulação CTMC/Gillespie, os casos de resposta da API, os parâmetros físicos efetivos esperados, o funcionamento do motor em C e os comandos para executar o projeto.

## 1. Visão Geral

O serviço simula a evolução de uma população de nêutrons ativos usando uma cadeia de Markov em tempo contínuo. A cada evento, um nêutron ativo pode:

- causar fissão;
- ser absorvido;
- escapar do sistema.

A simulação é didática e parametrizada. O código não contém constantes nucleares reais, presets físicos ou calibração de material. As taxas enviadas à API devem ser taxas efetivas já definidas pelo usuário ou por uma fonte externa de calibração.

O objetivo do serviço é responder se a trajetória simulada:

- extingue a população de nêutrons, caso `fizzle`;
- cresce até um limite configurado, caso `critical`;
- para por limite computacional ou temporal.

## 2. Casos de Resposta da API

Todos os casos abaixo são retornados pelo endpoint:

```http
POST /simulate
```

### 2.1 `fizzle`

Código:

```json
{
  "code": 0,
  "label": "fizzle"
}
```

Significado:

- a população de nêutrons ativos chegou a `0`;
- a cadeia de eventos acabou;
- não existe mais nêutron ativo para continuar a reação.

Exemplo típico:

```json
{
  "initial_neutrons": 1,
  "lambda_fission": 0.0,
  "lambda_absorption": 1.0,
  "lambda_escape": 0.0,
  "neutrons_per_fission": 2
}
```

Nesse exemplo, o único evento possível é absorção. O nêutron inicial é removido e a simulação termina como `fizzle`.

### 2.2 `critical`

Código:

```json
{
  "code": 1,
  "label": "critical"
}
```

Significado:

- a população de nêutrons atingiu ou ultrapassou `neutron_limit`;
- o motor para a simulação imediatamente para evitar explosão computacional;
- no contexto didático, esse caso representa crescimento sustentado até o limite configurado.

Exemplo típico:

```json
{
  "initial_neutrons": 1,
  "lambda_fission": 1.0,
  "lambda_absorption": 0.0,
  "lambda_escape": 0.0,
  "neutrons_per_fission": 3,
  "neutron_limit": 3
}
```

Nesse exemplo, todo evento é fissão. Como cada fissão consome o nêutron causador e adiciona `neutrons_per_fission`, a variação líquida é `neutrons_per_fission - 1`. Com `3`, a população vai de `1` para `3`, atingindo `critical`.

### 2.3 `max_time`

Código:

```json
{
  "code": 2,
  "label": "max_time"
}
```

Significado:

- a simulação alcançou o tempo máximo configurado em `max_time`;
- a população não chegou a `0`;
- a população também não atingiu `neutron_limit`;
- o resultado representa uma trajetória interrompida pelo horizonte temporal.

Exemplo típico:

```json
{
  "initial_neutrons": 1,
  "lambda_fission": 0.0,
  "lambda_absorption": 0.000000000001,
  "lambda_escape": 0.0,
  "neutrons_per_fission": 2,
  "max_time": 0.000000001
}
```

Nesse exemplo, a taxa de evento é muito baixa e o tempo máximo é muito curto. O próximo evento sorteado tende a ocorrer depois de `max_time`, então o motor encerra em `max_time`.

### 2.4 `max_events`

Código:

```json
{
  "code": 3,
  "label": "max_events"
}
```

Significado:

- a simulação atingiu o número máximo de eventos configurado em `max_events`;
- é uma trava de segurança contra execuções longas;
- útil quando a trajetória não extingue nem atinge criticalidade rapidamente.

Exemplo típico:

```json
{
  "initial_neutrons": 1,
  "lambda_fission": 1.0,
  "lambda_absorption": 0.0,
  "lambda_escape": 0.0,
  "neutrons_per_fission": 1,
  "max_events": 3
}
```

Nesse exemplo, a fissão produz `1` nêutron, mas o nêutron causador é consumido. A variação líquida é `0`, então a população permanece estável e o limite de eventos encerra a execução.

### 2.5 `max_points`

Código:

```json
{
  "code": 4,
  "label": "max_points"
}
```

Significado:

- a série temporal atingiu o número máximo de pontos retornáveis;
- é uma trava de memória e payload JSON;
- evita que a API retorne respostas grandes demais para o navegador ou para a VPS.

Exemplo típico:

```json
{
  "initial_neutrons": 1,
  "lambda_fission": 0.0,
  "lambda_absorption": 1.0,
  "lambda_escape": 0.0,
  "neutrons_per_fission": 2,
  "max_points": 1
}
```

Nesse exemplo, a série já começa com o ponto inicial em `t=0`. Como `max_points` é `1`, o motor para antes de simular outro evento.

### 2.6 Erro de validação `422`

Status HTTP:

```json
{
  "http_status": 422
}
```

Significado:

- a API rejeitou os parâmetros antes de chamar o motor C;
- o corpo da resposta contém `detail` com o erro de validação.

Exemplo inválido:

```json
{
  "initial_neutrons": 1,
  "lambda_fission": 0.0,
  "lambda_absorption": 0.0,
  "lambda_escape": 0.0,
  "neutrons_per_fission": 2
}
```

Esse input é inválido porque a soma das taxas é zero. Pelo menos uma taxa deve ser maior que zero.

## 3. Parâmetros Físicos Efetivos que Devem Ser Enviados

A API aceita dois caminhos:

- enviar diretamente as taxas efetivas `lambda_fission`, `lambda_absorption` e `lambda_escape`;
- omitir essas taxas e deixar a API derivá-las a partir do fallback físico didático.

O fallback atual usa um perfil de fissão rápida didático sem vazamento geométrico. Ele serve para apresentação de CTMC/Gillespie, não para cálculo real de criticidade, blindagem, projeto de reator ou projeto nuclear.

### 3.1 Parâmetros obrigatórios do modelo

```json
{
  "initial_neutrons": 1,
  "lambda_fission": 0.8,
  "lambda_absorption": 0.2,
  "lambda_escape": 0.1,
  "neutrons_per_fission": 2
}
```

#### `initial_neutrons`

Quantidade inicial de nêutrons ativos.

Regras:

- inteiro;
- maior ou igual a `1`;
- representa a população inicial em `t=0`.

#### `lambda_fission`

Taxa efetiva de fissão por nêutron ativo.

Interpretação:

- quanto maior, maior a chance de um nêutron causar fissão;
- deve usar a mesma unidade temporal de `lambda_absorption`, `lambda_escape` e `max_time`;
- deve ser maior ou igual a `0`.

#### `lambda_absorption`

Taxa efetiva de absorção por nêutron ativo.

Interpretação:

- representa eventos em que o nêutron deixa de participar da cadeia por absorção;
- reduz a população ativa em `1`;
- deve ser maior ou igual a `0`.

#### `lambda_escape`

Taxa efetiva de escape por nêutron ativo.

Interpretação:

- representa eventos em que o nêutron sai da região modelada;
- reduz a população ativa em `1`;
- deve ser maior ou igual a `0`.

#### `neutrons_per_fission`

Número inteiro de nêutrons ativos produzidos por evento de fissão.

Regra importante:

- o nêutron causador da fissão é consumido;
- a variação líquida da população é `neutrons_per_fission - 1`.

Exemplos:

- `neutrons_per_fission = 1`: população não cresce em eventos de fissão;
- `neutrons_per_fission = 2`: população cresce `+1` por fissão;
- `neutrons_per_fission = 3`: população cresce `+2` por fissão.

Se `neutrons_per_fission` não for enviado, a API usa:

```text
round(nu_u235)
```

Com o fallback atual:

```text
nu_u235 = 2.51
round(2.51) = 3
```

Essa aproximação existe porque o motor C atual usa número inteiro fixo de nêutrons por evento. Para uma versão física mais detalhada, o motor deveria sortear uma multiplicidade inteira por fissão com média `nu_u235`.

### 3.2 Fallback físico didático atual

Se a API não receber as variáveis físicas, ela usa as constantes abaixo.

```json
{
  "u235_enrichment_fraction": 0.05,
  "uranium_density_g_cm3": 19.0,
  "u235_atomic_mass_g_mol": 235.043924,
  "avogadro_constant": 6.02214076e23,
  "neutron_energy_regime": "fast",
  "neutron_energy_mev": 2.0,
  "sigma_f_u235_barns": 582.0,
  "sigma_a_u235_barns": 694.0,
  "nu_u235": 2.51,
  "geometry_model": "infinite_medium_no_leakage",
  "leakage_probability": 0.0,
  "non_leakage_probability": 1.0
}
```

Notas técnicas:

- `u235_enrichment_fraction = 0.05` representa 5% de U-235.
- `neutron_energy_regime = "fast"` usa `neutron_energy_mev = 2.0` como valor didático dentro da faixa rápida de aproximadamente `1–2 MeV`.
- `sigma_f_u235_barns = 582` e `sigma_a_u235_barns = 694` vêm de exemplos de referência para U-235, mas são usados aqui de forma didática junto ao perfil rápido.
- `nu_u235 = 2.51` representa a média de nêutrons liberados em fissão rápida de U-235.
- `geometry_model = "infinite_medium_no_leakage"` remove vazamento geométrico do fallback.
- `leakage_probability = 0.0` força `lambda_escape = 0` quando `lambda_escape` não é enviado.
- `non_leakage_probability = 1.0` assume que os nêutrons não vazam do meio modelado.

### 3.3 Como a API deriva as taxas efetivas

Quando `lambda_fission`, `lambda_absorption` ou `lambda_escape` não são enviados, a API calcula taxas efetivas aproximadas.

Primeiro calcula a densidade numérica de U-235:

```text
N_u235 =
  uranium_density_g_cm3
  * u235_enrichment_fraction
  / u235_atomic_mass_g_mol
  * avogadro_constant
```

Depois converte barns para cm²:

```text
1 barn = 1e-24 cm²
```

Em seguida calcula:

```text
lambda_fission =
  neutron_speed_cm_s
  * N_u235
  * sigma_f_u235_barns
  * 1e-24
  * non_leakage_probability
```

Como `sigma_a_u235_barns` representa absorção total no exemplo, o canal de absorção não-fissão usa:

```text
sigma_capture_barns =
  max(sigma_a_u235_barns - sigma_f_u235_barns, 0)
```

Então:

```text
lambda_absorption =
  neutron_speed_cm_s
  * N_u235
  * sigma_capture_barns
  * 1e-24
  * non_leakage_probability
```

Para vazamento:

```text
lambda_escape =
  neutron_speed_cm_s
  * N_u235
  * sigma_a_u235_barns
  * 1e-24
  * leakage_probability
```

Com o fallback sem vazamento:

```text
leakage_probability = 0
lambda_escape = 0
```

Se o cliente enviar explicitamente qualquer `lambda_*`, esse valor enviado tem prioridade sobre a taxa derivada correspondente.

### 3.4 Parâmetros de controle computacional

```json
{
  "max_time": 10.0,
  "max_events": 100000,
  "neutron_limit": 10000,
  "max_points": 5000,
  "seed": 123456789
}
```

#### `max_time`

Tempo máximo simulado.

Se o próximo evento sorteado ocorrer depois desse tempo, o motor encerra a simulação com `max_time`.

#### `max_events`

Número máximo de eventos CTMC permitidos.

É uma proteção contra loops longos ou trajetórias muito extensas.

#### `neutron_limit`

Limite superior de população ativa.

Quando a população atinge ou ultrapassa esse limite, a simulação retorna `critical`.

#### `max_points`

Número máximo de pontos retornados na série temporal.

Esse parâmetro limita:

- uso de memória no C;
- tamanho do JSON;
- custo de renderização no frontend.

#### `seed`

Seed do gerador pseudoaleatório.

Regras:

- opcional;
- se enviada, a execução é reprodutível;
- se omitida, a API gera uma seed aleatória com `secrets.randbits(64)`;
- a resposta sempre retorna a seed usada.

### 3.5 Limites constantes para VPS

Os limites de consumo e tempo ficam centralizados em `api_python/settings.py` e podem ser ajustados por variáveis de ambiente antes de subir o serviço.

Principais constantes:

```text
ATOMIC_DEFAULT_MAX_TIME
ATOMIC_DEFAULT_MAX_EVENTS
ATOMIC_DEFAULT_NEUTRON_LIMIT
ATOMIC_DEFAULT_MAX_POINTS
ATOMIC_VPS_MAX_TIME
ATOMIC_VPS_MAX_EVENTS
ATOMIC_VPS_MAX_NEUTRON_LIMIT
ATOMIC_VPS_MAX_POINTS
ATOMIC_VPS_REQUEST_WALL_TIME_LIMIT_SECONDS
```

Exemplo para VPS modesta:

```bash
export ATOMIC_DEFAULT_MAX_EVENTS=50000
export ATOMIC_DEFAULT_MAX_POINTS=2000
export ATOMIC_VPS_MAX_EVENTS=250000
export ATOMIC_VPS_MAX_POINTS=10000
export ATOMIC_VPS_REQUEST_WALL_TIME_LIMIT_SECONDS=1.5
```

Esses valores controlam:

- número máximo de eventos simulados;
- tamanho máximo da série retornada;
- tempo máximo simulado;
- metadado de limite de tempo de requisição para operação na VPS.

### 3.6 Exemplo completo de requisição com taxas explícitas

```bash
curl -X POST http://127.0.0.1:8000/simulate \
  -H 'Content-Type: application/json' \
  -d '{
    "initial_neutrons": 1,
    "lambda_fission": 0.8,
    "lambda_absorption": 0.2,
    "lambda_escape": 0.1,
    "neutrons_per_fission": 2,
    "max_time": 10.0,
    "max_events": 100000,
    "neutron_limit": 10000,
    "max_points": 5000,
    "seed": 20260517
  }'
```

### 3.7 Exemplo mínimo usando fallback físico

```bash
curl -X POST http://127.0.0.1:8000/simulate \
  -H 'Content-Type: application/json' \
  -d '{}'
```

Nesse caso, a API usa:

- constantes físicas didáticas do perfil rápido;
- limites padrão configurados em `api_python/settings.py`;
- seed aleatória;
- `neutrons_per_fission = round(nu_u235)`.

A resposta indica isso em:

```json
{
  "fallback": {
    "applied": true,
    "profile": "fast_fission_didactic_no_leakage",
    "rate_source": "derived_from_physical_parameters"
  },
  "physical_parameters": {
    "neutron_energy_regime": "fast",
    "geometry_model": "infinite_medium_no_leakage"
  }
}
```

### 3.8 O que ainda não é aceito diretamente

A API ainda não aceita diretamente:

- massa teórica de urânio;
- geometria do material;
- refletor;
- temperatura;
- espectro energético detalhado;
- distribuição de multiplicidade de nêutrons por fissão.

Esses dados pertencem a uma camada de calibração mais completa. A API atual aceita algumas variáveis físicas básicas, mas ainda reduz tudo para as taxas efetivas `lambda_fission`, `lambda_absorption` e `lambda_escape` antes de chamar o motor C.

### 3.9 Referências usadas no fallback

- NRC: urânio natural tem cerca de `0.7%` de U-235 e combustível comercial costuma usar enriquecimento de `3–5%`: `https://www.nrc.gov/materials/fuel-cycle-fac/ur-enrichment`
- NIST: massa isotópica do U-235 `235.043924`: `https://physics.nist.gov/PhysRefData/Handbook/Tables/uraniumtable1_a.htm`
- NIST: constante de Avogadro `6.02214076e23 mol^-1`: `https://www.nist.gov/node/1578986`
- IAEA: densidade do urânio aproximadamente `19 g/cm³`: `https://www.iaea.org/topics/spent-fuel-management/depleted-uranium`
- DOE/OSTI: exemplos de seção de choque, taxa de reação, `sigma_f = 582 barns`, `sigma_a = 694 barns` e `nu = 2.51` para fissão rápida de U-235: `https://www.osti.gov/servlets/purl/10144945`
- OSTI/BNL: nêutrons rápidos na faixa aproximada de `1–2 MeV`: `https://www.osti.gov/servlets/purl/1493196`
- DOE/OSTI: modelo infinito sem vazamento versus modelo finito com vazamento: `https://www.osti.gov/servlets/purl/10144945`

## 4. Funcionamento do Algoritmo de Gillespie em C

O motor principal está em:

```text
core_c/gillespie.c
core_c/gillespie.h
```

A função pública é:

```c
int gillespie_run(const GillespieInput *input, GillespieResult *result);
```

### 4.1 Estado da simulação

O estado mínimo da CTMC é:

```text
tempo atual
população atual de nêutrons ativos
número de eventos executados
série temporal de saída
estado do gerador pseudoaleatório
```

A população começa com `initial_neutrons` em `t = 0`.

### 4.2 Taxa total de eventos

Para uma população ativa `N`, a taxa total é:

```text
total_rate = N * (lambda_fission + lambda_absorption + lambda_escape)
```

Isso significa que cada nêutron ativo contribui com as mesmas taxas efetivas.

### 4.3 Sorteio do tempo até o próximo evento

O tempo até o próximo evento é sorteado de uma distribuição exponencial:

```text
dt = -log(U) / total_rate
```

Onde:

- `U` é um número pseudoaleatório uniforme em `(0, 1)`;
- `dt` é o avanço de tempo até o próximo evento;
- `total_rate` é a taxa total do estado atual.

Se `tempo atual + dt >= max_time`, o motor não executa o evento e encerra com `max_time`.

### 4.4 Sorteio do tipo de evento

Depois de sortear o tempo, o motor sorteia o tipo de evento usando as proporções das taxas:

```text
lambda_fission
lambda_absorption
lambda_escape
```

O sorteio é equivalente a escolher uma faixa dentro de:

```text
lambda_fission + lambda_absorption + lambda_escape
```

Se cair na faixa de fissão:

```text
N = N + (neutrons_per_fission - 1)
```

Se cair na faixa de absorção ou escape:

```text
N = N - 1
```

Absorção e escape têm efeitos iguais na população ativa atual: ambos removem um nêutron. A diferença física está na interpretação da taxa enviada.

### 4.5 Armazenamento da série temporal

O motor armazena dois arrays:

```text
times[]
neutrons[]
```

Cada evento aceito adiciona um ponto:

```text
times[i] = tempo do evento
neutrons[i] = população depois do evento
```

O ponto inicial também é armazenado:

```text
times[0] = 0.0
neutrons[0] = initial_neutrons
```

### 4.6 Travas de segurança

O C encerra a simulação quando ocorre qualquer uma das condições abaixo:

- `N == 0`: retorna `fizzle`;
- `N >= neutron_limit`: retorna `critical`;
- `tempo >= max_time`: retorna `max_time`;
- `events >= max_events`: retorna `max_events`;
- `points_count >= max_points`: retorna `max_points`;
- input inválido: retorna `invalid_input`;
- falha de alocação: retorna `allocation_failed`;
- erro numérico: retorna `numeric_error`.

### 4.7 Gerenciamento de memória

O motor C aloca a série temporal dinamicamente:

```c
result->times = calloc(...);
result->neutrons = calloc(...);
```

Depois que o Python copia os dados para listas Python, ele chama:

```c
gillespie_free_result(...)
```

Isso libera a memória alocada no C e evita vazamento de memória.

### 4.8 Relação entre C e Python

A API Python usa `ctypes` para:

- carregar `core_c/libgillespie.so`;
- montar a struct `GillespieInput`;
- chamar `gillespie_run`;
- ler `GillespieResult`;
- converter arrays C para listas Python;
- liberar a memória C com `gillespie_free_result`.

## 5. Como Executar o Serviço

Os comandos abaixo partem da raiz do projeto.

### 5.1 Compilar o motor C

```bash
make core
```

Esse comando gera:

```text
core_c/libgillespie.so
```

### 5.2 Criar ambiente Python

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r api_python/requirements.txt
```

### 5.3 Subir a API local

```bash
make run-api
```

Ou diretamente:

```bash
.venv/bin/python -m uvicorn api_python.main:app --reload
```

A API ficará disponível em:

```text
http://127.0.0.1:8000
```

Documentação interativa:

```text
http://127.0.0.1:8000/docs
```

Health check:

```bash
curl http://127.0.0.1:8000/health
```

Resposta esperada:

```json
{
  "status": "ok",
  "engine_loaded": true,
  "engine_error": null
}
```

### 5.4 Executar uma simulação

```bash
curl -X POST http://127.0.0.1:8000/simulate \
  -H 'Content-Type: application/json' \
  -d '{
    "initial_neutrons": 1,
    "lambda_fission": 0.8,
    "lambda_absorption": 0.2,
    "lambda_escape": 0.1,
    "neutrons_per_fission": 2,
    "max_time": 10.0,
    "max_events": 100000,
    "neutron_limit": 10000,
    "max_points": 5000
  }'
```

Como `seed` foi omitida, a API vai gerar uma seed automaticamente e retorná-la na resposta.

### 5.5 Executar testes

Testes C:

```bash
make test-c
```

Testes Python:

```bash
make test-python
```

Todos os testes:

```bash
make test
```

### 5.6 Executar teste de carga local

Com a API rodando:

```bash
make load-test
```

Ou diretamente:

```bash
.venv/bin/python scripts/load_test.py \
  --url http://127.0.0.1:8000/simulate \
  --requests 40 \
  --concurrency 40
```

Resposta esperada:

```text
requests=40 concurrency=40
success=40 failures=0
```

### 5.7 Abrir o frontend local

Abra o arquivo:

```text
frontend/index.html
```

O campo `API URL` deve apontar para:

```text
http://127.0.0.1:8000/simulate
```

Preencha os parâmetros, execute a simulação e visualize a série temporal no gráfico.

### 5.8 Executar o site Flask local

Além do HTML estático em `frontend/index.html`, o projeto agora possui um site Flask local em:

```text
site_flask/
```

Esse site:

- roda em `http://127.0.0.1:5000`;
- comunica com a API FastAPI em `http://127.0.0.1:8000`;
- usa Flask como proxy local para `POST /simulate`;
- possui dropdown de presets físicos;
- permite editar variáveis físicas e limites;
- mostra uma imagem placeholder diferente para cada caso retornado pela API;
- exibe gráfico e JSON completo da resposta.

Para executar:

```bash
make core
source .venv/bin/activate
make run-api
```

Em outro terminal:

```bash
source .venv/bin/activate
make run-site
```

Abra:

```text
http://127.0.0.1:5000
```

Se a API estiver em outra URL, configure antes de iniciar o Flask:

```bash
export ATOMIC_API_BASE_URL=http://127.0.0.1:8000
make run-site
```

Os assets placeholder ficam em:

```text
site_flask/static/assets/status/
```

Mapeamento atual:

```text
idle.svg        estado inicial
fizzle.svg      população chegou a zero
critical.svg    limite de nêutrons atingido
max_time.svg    tempo máximo atingido
max_events.svg  limite de eventos atingido
max_points.svg  limite de pontos atingido
not_run.svg     simulação não executada pelo motor
error.svg       erro HTTP ou falha de comunicação
```

## 6. Checklist Operacional

Antes de apresentar:

- rode `make core`;
- rode `make test`;
- suba a API com `make run-api`;
- confira `http://127.0.0.1:8000/health`;
- execute uma simulação manual;
- execute o teste de carga com 40 requisições;
- suba o site Flask com `make run-site`;
- abra `http://127.0.0.1:5000`;
- confirme que o site consegue chamar `POST /simulate`.
