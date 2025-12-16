import torch
from torch import nn, Tensor

class MLP(nn.Sequential):

    def __init__(self, *layer_sizes, Activation: type = nn.ReLU):
        assert len(layer_sizes) >= 2
        layers = []

        for size1, size2 in zip(layer_sizes[:-2], layer_sizes[1:-1]):
            layers += [
                nn.Linear(size1, size2),
                Activation()
            ]
        
        size1, size2 = layer_sizes[-2:]
        layers.append(nn.Linear(size1, size2))

        super().__init__(*layers)
