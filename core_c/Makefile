CC ?= gcc
CFLAGS ?= -O2 -std=c11 -Wall -Wextra -Werror -pedantic -fPIC
LDFLAGS ?= -shared
LDLIBS ?= -lm

LIB := libgillespie.so
OBJ := gillespie.o
TEST_BIN := test_gillespie

.PHONY: all test clean

all: $(LIB)

$(LIB): $(OBJ)
	$(CC) $(LDFLAGS) -o $@ $^ $(LDLIBS)

gillespie.o: gillespie.c gillespie.h
	$(CC) $(CFLAGS) -c gillespie.c -o $@

$(TEST_BIN): test_gillespie.c gillespie.c gillespie.h
	$(CC) $(CFLAGS) test_gillespie.c gillespie.c -o $@ $(LDLIBS)

test: $(TEST_BIN)
	./$(TEST_BIN)

clean:
	rm -f $(OBJ) $(LIB) $(TEST_BIN)

