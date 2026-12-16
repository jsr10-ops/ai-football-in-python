# AI football in Python

A 3v3 football simulation where each player is driven by a small neural network. The teams are trained by selection and mutation, in plain Python. pygame is only needed to watch a match.

## Files

- `football.py` - the pitch, the ball, the players and the match rules
- `brain.py` - the neural network
- `evolve.py` - training by selection and mutation
- `play.py` - opens a window and plays one match with the shipped team
- `teams.json` - the trained team from the video (generation 175 of that run)

## Run it

Python 3 with pygame installed:

```bash
pip install pygame
```

Watch the trained team play one match:

```bash
python3 play.py
```

Train a team from scratch, 300 generations:

```bash
python3 evolve.py 300 300
```

`evolve.py` takes two numbers: how many generations in total, and how many to run in this pass, so you can stop and pick up later from the saved state.

This is the exact command behind the team in the video. The pitch width follows a curriculum and the environment variable is what sets it; the plain command gives a different, weaker curve:

```bash
BB_PITCH="350:8,600:16,900:1000" python3 evolve.py 300 300
```

## The network

32 inputs, 12 hidden, 3 outputs, 435 weights. There is no backpropagation anywhere: the network is only ever changed by selection, crossover and mutation.

One honest line about the run in the video: the team learned to defend and to attack, but it never learned to collect a loose ball, which is what the video is about.
