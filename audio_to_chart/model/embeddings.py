import torch
from torch import nn, Tensor
from .mlp import MLP

class FourierTimeEmbedding(nn.Module):
    def __init__(self, d_model, hidden_dim, num_frequencies=32, freq_initialization: str = 'rand'):
        super().__init__()
        if freq_initialization == 'rand':
            freqs = torch.randn(num_frequencies)
        elif freq_initialization == 'log':
            freqs = torch.logspace(-1.5, 1.0, num_frequencies)
        else:
            raise ValueError(f'Invalid initialization {freq_initialization=}')
        
        self.freqs = nn.Parameter(freqs)
        self.proj = MLP(2*num_frequencies, hidden_dim, d_model, Activation=nn.SiLU)

    def forward(self, t: Tensor) -> Tensor:
        """
        t: (B, T)
        returns: (B, D, T)
        """
        t = t.unsqueeze(-1)                 # (B, T, 1)
        angles = t * self.freqs             # (B, T, F)
        features = torch.cat(
            [angles.sin(), angles.cos()], dim=-1
        )
        emb: Tensor = self.proj(features)   # (B, T, D)
        return emb.transpose(1, 2)


class FullEmbedding(nn.Module):

    def __init__(self, d_model: int):
        self.type_embedding = nn.Embedding(35, d_model, 0)
        self.time_embedding = FourierTimeEmbedding(d_model, d_model * 2, 32)
        self.dur_embedding = FourierTimeEmbedding(d_model, d_model * 2, 16, 'log')


    def forward(self, token_matrix: Tensor) -> Tensor:

        type_enc = token_matrix[:, 0].int()
        time_enc = token_matrix[:, 1]
        dur_enc = token_matrix[:, 2]

        return self.type_embedding(type_enc) + self.time_embedding(time_enc) + self.dur_embedding(dur_enc)