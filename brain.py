"""The brain: a small neural network, written from scratch."""
import math
import random

N_INPUTS = 32
N_HIDDEN = 12
N_OUTPUTS = 3

W1 = 0
B1 = W1 + N_HIDDEN * N_INPUTS
W2 = B1 + N_HIDDEN
B2 = W2 + N_OUTPUTS * N_HIDDEN
SIZE = B2 + N_OUTPUTS


def random_brain(rng):
    return [rng.uniform(-1.0, 1.0) for _ in range(SIZE)]


def think(g, x):
    """Feed 32 numbers in, get 3 numbers out: run x, run y, kick."""
    h = [0.0] * N_HIDDEN
    w = W1
    for j in range(N_HIDDEN):
        total = 0.0
        for i in range(N_INPUTS):
            total += g[w] * x[i]
            w += 1
        h[j] = math.tanh(total + g[B1 + j])

    out = [0.0] * N_OUTPUTS
    w = W2
    for k in range(N_OUTPUTS):
        total = 0.0
        for j in range(N_HIDDEN):
            total += g[w] * h[j]
            w += 1
        out[k] = math.tanh(total + g[B2 + k])

    return out
