"""
Vult Code Generation Package
=============================
Gera código DSP em linguagem Vult a partir de blocos de circuito analógico.

Três estratégias:
1. Linear (filtros RC, op-amps com realimentação): Análise nodal modificada + trapezoidal
2. Não-linear (JFET, diodos, saturação): Modelos simplificados com tanh/Newton
3. Templates comportamentais (PT2399, osciladores): Código pré-escrito parametrizado
"""

from .linear import LinearCircuitToVult
from .nonlinear import NonLinearModels
from .templates import BehavioralTemplates
from .generator import VultGenerator

__all__ = [
    'LinearCircuitToVult',
    'NonLinearModels', 
    'BehavioralTemplates',
    'VultGenerator'
]