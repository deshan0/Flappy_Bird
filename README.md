# Flappy Bird AI with NEAT Algorithm

An AI training project where neural networks learn to play Flappy Bird using the NEAT (NeuroEvolution of Augmenting Topologies) algorithm.

## Features

- 🤖 **AI Evolution**: Watch neural networks evolve over generations
- 🌦️ **Dynamic Weather**: Rain and snow effects that affect gameplay
- 📊 **Real-time Statistics**: Live tracking of AI performance
- 🎯 **Adaptive Difficulty**: Game gets harder as AI improves
- 👁️ **Vision Visualization**: See what the AI is "looking at"
- 🔄 **Oscillating Pipes**: Moving obstacles for extra challenge

## Requirements

```bash
pip install pygame neat-python
```

## How to Run

```bash
python flappy.py
```

## Controls

- **OSC Button**: Toggle oscillating pipes
- **Weather Button**: Cycle through weather effects (Normal → Rain → Snow)
- **Lines Button**: Toggle AI vision lines

## Configuration

Edit `config-feedforward.txt` to adjust NEAT parameters:
- Population size
- Mutation rates
- Network topology settings

## Project Structure

```
Flappy_Bird/
├── flappy.py              # Main game and AI logic
├── config-feedforward.txt # NEAT algorithm configuration  
├── visualize.py           # Network visualization utilities
└── imgs/                  # Game sprite images
    ├── bird1.png
    ├── bird2.png
    ├── bird3.png
    ├── pipe.png
    ├── bg.png
    └── base.png
```

## How It Works

1. **Population**: 50 AI birds start each generation
2. **Neural Network**: Each bird has a 3-input, 1-output network
3. **Inputs**: Bird Y position, distance to top pipe, distance to bottom pipe
4. **Output**: Jump decision (>0.5 = jump)
5. **Evolution**: Best performers reproduce, creating the next generation
6. **Fitness**: Survival time + score bonuses - collision penalties

## Generations Progress

- **Generation 1-5**: Birds learn basic survival
- **Generation 10-20**: Gap navigation emerges  
- **Generation 30+**: Advanced prediction and optimization

## License

MIT License - Feel free to use and modify!