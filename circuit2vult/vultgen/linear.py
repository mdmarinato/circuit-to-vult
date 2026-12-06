#!/usr/bin/env python3
"""
Linear Circuit to Vult Converter
================================
Converte circuitos lineares (RC, op-amps com realimentacao) para Vult
usando Analise Nodal Modificada (MNA) + discretizacao trapezoidal.

Cada capacitor vira uma variavel de estado `mem` no Vult.
A equacao diferencial: C * dv/dt = i  ->  v[n] = v[n-1] + (T/C) * (i[n] + i[n-1])/2
Em Vult: mem = mem + (dt/C) * (corrente_atual + corrente_anterior) / 2
"""

import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
from collections import defaultdict
import re


@dataclass
class LinearComponent:
    """Componente linear para analise nodal"""
    nome: str
    tipo: str  # 'R', 'C', 'V', 'I', 'E', 'G', 'H', 'F' (fontes controladas)
    nos: List[int]  # indices dos nos (0 = GND)
    valor: float
    modelo: str = ""  # para fontes controladas: ganho, etc


@dataclass
class MNASystem:
    """Sistema MNA: G * x = s, onde x = [v; i_sources]"""
    G: np.ndarray  # Matriz de condutancia
    C: np.ndarray  # Matriz de capacitancia (para derivadas)
    B: np.ndarray  # Matriz de fontes de tensao
    node_map: Dict[str, int]  # nome do no -> indice
    voltage_sources: List[str]  # nomes das fontes de tensao
    capacitor_nodes: List[int]  # nos que tem capacitores para GND


class LinearCircuitToVult:
    """Converte circuito linear para codigo Vult"""
    
    def __init__(self, sample_rate: float = 48000.0):
        self.sample_rate = sample_rate
        self.dt = 1.0 / sample_rate
        self.components: List[LinearComponent] = []
        self.node_names: List[str] = ["GND"]  # indice 0 = GND
        self.node_to_idx: Dict[str, int] = {"GND": 0, "0": 0}
        self.next_node_idx = 1
        self.v_source_names: List[str] = []
        self.state_vars: List[str] = []  # nomes das variaveis de estado (capacitores)
    
    def add_node(self, name: str) -> int:
        """Registra no e retorna indice"""
        if name not in self.node_to_idx:
            self.node_to_idx[name] = self.next_node_idx
            self.node_names.append(name)
            self.next_node_idx += 1
        return self.node_to_idx[name]
    
    def get_node_idx(self, name: str) -> int:
        return self.node_to_idx.get(name, self.add_node(name))
    
    def add_resistor(self, name: str, n1: str, n2: str, value: float):
        """Adiciona resistor: condutancia G = 1/R entre n1 e n2"""
        idx1, idx2 = self.get_node_idx(n1), self.get_node_idx(n2)
        self.components.append(LinearComponent(name, 'R', [idx1, idx2], 1.0/value))
    
    def add_capacitor(self, name: str, n1: str, n2: str, value: float):
        """Adiciona capacitor: capacitancia C entre n1 e n2"""
        idx1, idx2 = self.get_node_idx(n1), self.get_node_idx(n2)
        self.components.append(LinearComponent(name, 'C', [idx1, idx2], value))
        # Registra no para variavel de estado se um terminal for GND
        if idx1 == 0 and idx2 != 0:
            self.state_vars.append(f"mem_{name}")
        elif idx2 == 0 and idx1 != 0:
            self.state_vars.append(f"mem_{name}")
    
    def add_vsource(self, name: str, n1: str, n2: str, value: float = 0):
        """Adiciona fonte de tensao independente"""
        idx1, idx2 = self.get_node_idx(n1), self.get_node_idx(n2)
        self.components.append(LinearComponent(name, 'V', [idx1, idx2], value))
        self.v_source_names.append(name)
    
    def add_isource(self, name: str, n1: str, n2: str, value: float):
        """Adiciona fonte de corrente independente (n1 -> n2)"""
        idx1, idx2 = self.get_node_idx(n1), self.get_node_idx(n2)
        self.components.append(LinearComponent(name, 'I', [idx1, idx2], value))
    
    def add_vcvs(self, name: str, n_out_p: str, n_out_n: str, 
                 n_ctrl_p: str, n_ctrl_n: str, gain: float):
        """VCVS: Fonte de tensao controlada por tensao (E)"""
        # No MNA, VCVS e tratada como fonte de tensao com equacao extra
        # Por simplicidade, modelamos como fonte de corrente controlada (G) com resistencia de saida alta
        # Ou usamos stamp de VCVS completo
        self.components.append(LinearComponent(
            name, 'E', 
            [self.get_node_idx(n_out_p), self.get_node_idx(n_out_n),
             self.get_node_idx(n_ctrl_p), self.get_node_idx(n_ctrl_n)],
            gain
        ))
    
    def add_vccs(self, name: str, n_out_p: str, n_out_n: str,
                 n_ctrl_p: str, n_ctrl_n: str, gm: float):
        """VCCS: Fonte de corrente controlada por tensao (G) - transcondutancia"""
        self.components.append(LinearComponent(
            name, 'G',
            [self.get_node_idx(n_out_p), self.get_node_idx(n_out_n),
             self.get_node_idx(n_ctrl_p), self.get_node_idx(n_ctrl_n)],
            gm
        ))
    
    def add_opamp_ideal(self, name: str, n_out: str, n_inv: str, n_ninv: str, 
                        vcc: str, vee: str):
        """
        Adiciona op-amp ideal como VCVS com ganho infinito (aproximado por 1e6)
        Na pratica, para circuitos com realimentacao, o ganho alto força V+ = V-
        """
        # Modelo simplificado: buffer de tensao com ganho alto
        # Para analise nodal, usamos ganho finito alto
        self.add_vcvs(f"{name}_amp", n_out, vee, n_ninv, n_inv, 1e6)
        # Alimentacao nao modelada no linear (assume rails infinitos)
    
    def build_mna(self) -> MNASystem:
        """Constrói matrizes MNA: [G  B; B^T 0] * [v; i_v] = [i; v_v]"""
        n_nodes = len(self.node_names) - 1  # exclui GND (indice 0)
        n_vsrc = len(self.v_source_names)
        
        # Tamanho total: n_nodes + n_vsrc
        N = n_nodes + n_vsrc
        G = np.zeros((N, N))
        C = np.zeros((N, N))
        B = np.zeros((N, n_vsrc))
        
        # Mapeia nome de fonte de tensao -> indice em B
        vsrc_to_idx = {name: i for i, name in enumerate(self.v_source_names)}
        
        for comp in self.components:
            if comp.tipo == 'R':
                g = comp.valor  # condutancia
                n1, n2 = comp.nos
                if n1 != 0 and n2 != 0:
                    G[n1-1, n1-1] += g
                    G[n2-1, n2-1] += g
                    G[n1-1, n2-1] -= g
                    G[n2-1, n1-1] -= g
                elif n1 != 0:
                    G[n1-1, n1-1] += g
                elif n2 != 0:
                    G[n2-1, n2-1] += g
            
            elif comp.tipo == 'C':
                c = comp.valor
                n1, n2 = comp.nos
                if n1 != 0 and n2 != 0:
                    C[n1-1, n1-1] += c
                    C[n2-1, n2-1] += c
                    C[n1-1, n2-1] -= c
                    C[n2-1, n1-1] -= c
                elif n1 != 0:
                    C[n1-1, n1-1] += c
                elif n2 != 0:
                    C[n2-1, n2-1] += c
            
            elif comp.tipo == 'V':
                # Fonte de tensao: adiciona linha/coluna em B
                n1, n2 = comp.nos
                vsrc_idx = vsrc_to_idx.get(comp.nome, -1)
                if vsrc_idx >= 0:
                    if n1 != 0:
                        B[n1-1, vsrc_idx] = 1
                        B[n_vsrc + vsrc_idx, n1-1] = 1
                    if n2 != 0:
                        B[n2-1, vsrc_idx] = -1
                        B[n_vsrc + vsrc_idx, n2-1] = -1
            
            elif comp.tipo == 'I':
                # Fonte de corrente: vetor fonte (lado direito)
                pass  # Tratado no vetor fonte
            
            elif comp.tipo == 'G':  # VCCS
                gm = comp.valor
                n_out_p, n_out_n, n_ctrl_p, n_ctrl_n = comp.nos
                # I_out = gm * (V_ctrl_p - V_ctrl_n)
                # Stamp: G[out_p, ctrl_p] += gm, G[out_p, ctrl_n] -= gm, etc.
                for out_n, ctrl_n, sign in [(n_out_p, n_ctrl_p, 1), (n_out_p, n_ctrl_n, -1),
                                             (n_out_n, n_ctrl_p, -1), (n_out_n, n_ctrl_n, 1)]:
                    if out_n != 0 and ctrl_n != 0:
                        G[out_n-1, ctrl_n-1] += sign * gm
                    elif out_n != 0:
                        pass  # ctrl e GND
            
            elif comp.tipo == 'E':  # VCVS
                # V_out = gain * (V_ctrl_p - V_ctrl_n)
                # Tratamento similar a fonte de tensao com equacao controlada
                gain = comp.valor
                n_out_p, n_out_n, n_ctrl_p, n_ctrl_n = comp.nos
                # Para simplificacao, modela como VCCS com R_out muito alta
                # Ou usa stamp completo de VCVS
                pass
        
        return MNASystem(G, C, B, self.node_to_idx.copy(), self.v_source_names.copy(), 
                         self.state_vars.copy())
    
    def discretize_trapezoidal(self, mna: MNASystem) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Discretizacao trapezoidal (bilinear transform):
        C * dv/dt + G * v = B * u
        -> (C/dt + G/2) * v[n] = (C/dt - G/2) * v[n-1] + B * (u[n] + u[n-1])/2
        
        Para variaveis de estado (capacitores), isolamos:
        v_C[n] = v_C[n-1] + (dt/C) * i_C_avg
        """
        n = mna.G.shape[0]
        dt = self.dt
        
        # Matrizes do sistema discretizado
        # A * v[n] = A_prev * v[n-1] + B_disc * u_avg
        A = mna.C / dt + mna.G / 2
        A_prev = mna.C / dt - mna.G / 2
        B_disc = mna.B / 2
        
        return A, A_prev, B_disc
    
    def generate_vult_code(self, block_name: str, inputs: List[str], outputs: List[str],
                           state_names: List[str]) -> str:
        """
        Gera codigo Vult para o bloco linear.
        Usa a forma de estado: mem = mem + dt * (A * v + B * u)
        """
        lines = []
        lines.append(f"// {block_name} - Linear Circuit (Auto-generated)")
        lines.append(f"// Sample rate: {self.sample_rate} Hz")
        lines.append("")
        
        # Funcao interna
        args = ", ".join(inputs)
        if args:
            lines.append(f"fun {block_name}_do({args}) : {', '.join(outputs)} {{")
        else:
            lines.append(f"fun {block_name}_do() : {', '.join(outputs)} {{")
        
        # Variaveis de estado (mem)
        for state in state_names:
            lines.append(f"  mem {state} = 0.0;")
        
        lines.append("")
        lines.append("  // Constantes")
        lines.append(f"  mem dt = {self.dt:.10f};")
        lines.append("")
        lines.append("  // Processamento")
        lines.append("  // TODO: Implementar equacoes de estado baseadas em MNA")
        lines.append("  // v[n] = A_inv * (A_prev * v[n-1] + B * u_avg)")
        lines.append("")
        
        # Placeholder para saidas
        for out in outputs:
            lines.append(f"  mem {out} = 0.0;")
        
        lines.append("")
        lines.append(f"  return {', '.join(outputs)};")
        lines.append("}")
        lines.append("")
        
        # Wrapper process (empty body)
        lines.append(f"process {block_name}({args}) {{")
        lines.append("}")
        lines.append("")
        
        return "\n".join(lines)
    
    def generate_state_space_vult(self, block_name: str, 
                                    A: np.ndarray, A_prev: np.ndarray, B: np.ndarray,
                                    input_nodes: List[int], output_nodes: List[int],
                                    state_nodes: List[int],
                                    input_names: List[str], output_names: List[str],
                                    state_names: List[str]) -> str:
        """
        Gera codigo Vult na forma de espaco de estados:
        x[n] = Ad * x[n-1] + Bd * u[n]
        y[n] = Cd * x[n] + Dd * u[n]
        
        Onde x sao as tensoes nos nos dos capacitores (variaveis de estado)
        """
        lines = []
        lines.append(f"// {block_name} - State Space (Auto-generated from MNA)")
        lines.append(f"// Sample rate: {self.sample_rate} Hz")
        lines.append("")
        
        n_states = len(state_nodes)
        n_inputs = len(input_nodes)
        n_outputs = len(output_nodes)
        
        if n_states == 0:
            return self.generate_vult_code(block_name, input_names, output_names, state_names)
        
        # Extrai submatrizes para estados
        # Assume que os primeiros n_states nos do sistema MNA sao os estados
        # (ordem: nos nao-GND, depois fontes de tensao)
        
        # Para simplificacao, vamos gerar a forma canonica
        args = ", ".join(input_names)
        if args:
            lines.append(f"fun {block_name}_do({args}) : {', '.join(output_names)} {{")
        else:
            lines.append(f"fun {block_name}_do() : {', '.join(output_names)} {{")
        
        # Estado
        for sname in state_names:
            lines.append(f"  mem {sname} = 0.0;")
        
        lines.append("")
        lines.append("  // Matrizes discretizadas (pre-computed)")
        lines.append(f"  mem dt = {self.dt:.10f};")
        lines.append("")
        
        # Coeficientes Ad (n_states x n_states)
        lines.append("  // Ad matrix")
        for i in range(n_states):
            for j in range(n_states):
                # Placeholder - calcular A_inv * A_prev
                val = 0.0 if i != j else 1.0
                lines.append(f"  mem Ad_{i}_{j} = {val:.6f};")
        
        lines.append("")
        lines.append("  // Bd matrix")
        for i in range(n_states):
            for j in range(n_inputs):
                val = 0.0
                lines.append(f"  mem Bd_{i}_{j} = {val:.6f};")
        
        lines.append("")
        lines.append("  // Cd matrix")
        for i in range(n_outputs):
            for j in range(n_states):
                val = 1.0 if i == j and j < n_states else 0.0
                lines.append(f"  mem Cd_{i}_{j} = {val:.6f};")
        
        lines.append("")
        lines.append("  // Dd matrix")
        for i in range(n_outputs):
            for j in range(n_inputs):
                val = 0.0
                lines.append(f"  mem Dd_{i}_{j} = {val:.6f};")
        
        lines.append("")
        lines.append("  // Update de estado")
        for i, sname in enumerate(state_names):
            expr = f"{sname}"
            # x_new = sum(Ad_ij * x_j) + sum(Bd_ij * u_j)
            terms = []
            for j in range(n_states):
                if j < len(state_names):
                    terms.append(f"Ad_{i}_{j} * {state_names[j]}")
            for j, iname in enumerate(input_names):
                terms.append(f"Bd_{i}_{j} * {iname}")
            if terms:
                expr = " + ".join(terms)
            lines.append(f"  {sname} = {expr};")
        
        lines.append("")
        lines.append("  // Saidas")
        for i, oname in enumerate(output_names):
            terms = []
            for j in range(n_states):
                if j < len(state_names):
                    terms.append(f"Cd_{i}_{j} * {state_names[j]}")
            for j, iname in enumerate(input_names):
                terms.append(f"Dd_{i}_{j} * {iname}")
            if terms:
                lines.append(f"  mem {oname} = {' + '.join(terms)};")
            else:
                lines.append(f"  mem {oname} = 0.0;")
        
        lines.append("")
        lines.append(f"  return {', '.join(output_names)};")
        lines.append("}")
        lines.append("")
        
        # Wrapper process (empty body)
        lines.append(f"process {block_name}({args}) {{")
        lines.append("}")
        lines.append("")
        
        return "\n".join(lines)


def create_rc_filter_example() -> str:
    """Exemplo: Filtro RC passa-baixa simples"""
    conv = LinearCircuitToVult(48000)
    
    # Vin -> R -> Vout -> C -> GND
    conv.add_node("vin")
    conv.add_node("vout")
    conv.add_resistor("R1", "vin", "vout", 10000)  # 10k
    conv.add_capacitor("C1", "vout", "GND", 100e-9)  # 100nF
    
    # Gera codigo
    return conv.generate_vult_code("rc_lpf", ["vin"], ["vout"], ["mem_C1"])


def create_sallen_key_lpf_example() -> str:
    """Exemplo: Filtro Sallen-Key passa-baixa 2a ordem"""
    conv = LinearCircuitToVult(48000)
    
    # No: vin, v1, v2, vout
    conv.add_node("vin")
    conv.add_node("v1")
    conv.add_node("v2")
    conv.add_node("vout")
    
    # R1: vin -> v1
    conv.add_resistor("R1", "vin", "v1", 10000)
    # C1: v1 -> GND
    conv.add_capacitor("C1", "v1", "GND", 100e-9)
    # R2: v1 -> v2
    conv.add_resistor("R2", "v1", "v2", 10000)
    # C2: v2 -> vout
    conv.add_capacitor("C2", "v2", "vout", 100e-9)
    # Op-amp buffer: vout = v2 (ganho 1)
    # Modelado como VCVS com ganho alto
    conv.add_vcvs("OA1", "vout", "GND", "v2", "GND", 1e6)
    
    return conv.generate_vult_code("sallen_key_lpf", ["vin"], ["vout"], ["mem_C1", "mem_C2"])


if __name__ == "__main__":
    print("=== RC Lowpass ===")
    print(create_rc_filter_example())
    print()
    print("=== Sallen-Key LPF ===")
    print(create_sallen_key_lpf_example())