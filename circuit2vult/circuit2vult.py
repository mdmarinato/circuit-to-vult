#!/usr/bin/env python3
"""Run the experimental vector PDF to Vult pipeline.

Stages cover PDF triage, extraction, component detection, net reconstruction,
repair, SPICE, functional block classification, Vult generation, and validation.
Run this command with --help for usage and --list-stages for stage descriptions.
"""

import json
import sys
import subprocess
import argparse
from pathlib import Path
from typing import List, Dict, Any, Optional
from enum import Enum


class Stage(Enum):
    TRIAGE = "triage"
    EXTRACT = "extract"
    COMPONENTS = "components"
    NETS = "nets"
    REPAIR = "repair"
    SPICE = "spice"
    BLOCKS = "blocks"
    VULTGEN = "vultgen"
    VALIDATE = "validate"
    ALL = "all"


STAGE_ORDER = [
    Stage.TRIAGE,
    Stage.EXTRACT,
    Stage.COMPONENTS,
    Stage.NETS,
    Stage.REPAIR,
    Stage.SPICE,
    Stage.BLOCKS,
    Stage.VULTGEN,
    Stage.VALIDATE,
]

STAGE_DESCRIPTIONS = {
    Stage.TRIAGE: "Inspect PDF drawing, text, and pages",
    Stage.EXTRACT: "Extract raw geometry and text",
    Stage.COMPONENTS: "Detect components and values",
    Stage.NETS: "Reconstruct nets and wires",
    Stage.REPAIR: "Repair and validate extracted data",
    Stage.SPICE: "Generate and simulate a SPICE netlist",
    Stage.BLOCKS: "Identify functional blocks",
    Stage.VULTGEN: "Generate Vult code",
    Stage.VALIDATE: "Validate Vult against SPICE",
}

STAGE_SCRIPTS = {
    Stage.TRIAGE: "triage.py",
    Stage.EXTRACT: "extract.py",
    Stage.COMPONENTS: "components.py",
    Stage.NETS: "nets.py",
    Stage.REPAIR: "repair.py",
    Stage.SPICE: "spice.py",
    Stage.BLOCKS: "blocks.py",
    Stage.VULTGEN: "vultgen/generator.py",
    Stage.VALIDATE: "validate.py",
}

STAGE_INPUTS = {
    Stage.TRIAGE: ["pdf"],
    Stage.EXTRACT: ["pdf"],
    Stage.COMPONENTS: ["extract"],
    Stage.NETS: ["extract", "components"],
    Stage.REPAIR: ["extract", "components", "nets"],
    Stage.SPICE: ["components", "nets"],
    Stage.BLOCKS: ["extract", "components", "nets"],
    Stage.VULTGEN: ["blocks", "components", "nets"],
    Stage.VALIDATE: ["blocks", "vultgen", "spice"],
}

STAGE_OUTPUTS = {
    Stage.TRIAGE: "triage_report.json",
    Stage.EXTRACT: "extract.json",
    Stage.COMPONENTS: "components.json",
    Stage.NETS: "nets.json",
    Stage.REPAIR: "repair_report.json",
    Stage.SPICE: "spice",  # directory
    Stage.BLOCKS: "blocks.json",
    Stage.VULTGEN: "vultgen",  # directory
    Stage.VALIDATE: "validation_report.json",
}


class PipelineRunner:
    """Executa o pipeline completo ou etapas individuais"""
    
    def __init__(self, pdf_path: Path, out_dir: Path, script_dir: Path):
        self.pdf_path = pdf_path
        # out_dir é relativo ao diretório do projeto, script_dir é onde estão os .py
        # Precisamos que out_dir seja absoluto
        self.out_dir = out_dir.resolve()
        self.script_dir = script_dir
        self.out_dir.mkdir(parents=True, exist_ok=True)
        
        # Paths de arquivos intermediários - usa caminhos absolutos baseados em out_dir
        self.paths = {}
        for stage, fname in STAGE_OUTPUTS.items():
            if fname.endswith("/"):
                self.paths[stage.value] = (out_dir / fname.rstrip("/")).resolve()
                self.paths[fname.rstrip("/")] = (out_dir / fname.rstrip("/")).resolve()
            else:
                self.paths[stage.value] = (out_dir / fname).resolve()
        
        # Aliases para compatibilidade (garante que existam)
        self.paths["extract"] = self.paths.get("extract", out_dir / "extract.json")
        self.paths["components"] = self.paths.get("components", out_dir / "components.json")
        self.paths["nets"] = self.paths.get("nets", out_dir / "nets.json")
        self.paths["repair"] = self.paths.get("repair", out_dir / "repair_report.json")
        self.paths["blocks"] = self.paths.get("blocks", out_dir / "blocks.json")
        self.paths["spice"] = self.paths.get("spice", out_dir / "spice")
        self.paths["vultgen"] = self.paths.get("vultgen", out_dir / "vultgen")
        self.paths["vult"] = self.paths.get("vult", out_dir / "vult")
        
        # Cria subdiretórios
        (out_dir / "spice").mkdir(exist_ok=True)
        (out_dir / "vultgen").mkdir(exist_ok=True)
        (out_dir / "vult").mkdir(exist_ok=True)
    
    def run_stage(self, stage: Stage, extra_args: List[str] = None) -> bool:
        """Executa uma etapa específica"""
        script_name = STAGE_SCRIPTS[stage]
        script_path = self.script_dir / script_name
        
        if not script_path.exists():
            print(f"ERROR: Script not found: {script_path}")
            return False
        
        print(f"\n{'='*60}")
        print(f"STAGE: {stage.value.upper()} - {STAGE_DESCRIPTIONS[stage]}")
        print(f"{'='*60}")
        
        # Constrói comando
        cmd = [sys.executable, str(script_path)]
        
        pdf_abs = self.pdf_path.resolve()
        
        if stage == Stage.TRIAGE:
            cmd.extend([str(pdf_abs), "--json"])
        
        elif stage == Stage.EXTRACT:
            cmd.extend([str(pdf_abs), str(self.paths["extract"])])
        
        elif stage == Stage.COMPONENTS:
            cmd.extend([str(self.paths["extract"]), str(self.paths["components"])])
        
        elif stage == Stage.NETS:
            cmd.extend([
                str(self.paths["extract"]), 
                str(self.paths["components"]), 
                str(self.paths["nets"])
            ])
        
        elif stage == Stage.REPAIR:
            cmd.extend([
                str(self.paths["extract"]),
                str(self.paths["components"]),
                str(self.paths["nets"]),
                str(self.paths["repair"])
            ])
        
        elif stage == Stage.SPICE:
            cmd.extend([
                str(self.paths["components"]),
                str(self.paths["nets"]),
                str(self.paths["spice"] / "circuit.cir"),
                "--sim"
            ])
        
        elif stage == Stage.BLOCKS:
            cmd.extend([
                str(self.paths["extract"]),
                str(self.paths["components"]),
                str(self.paths["nets"]),
                str(self.paths["blocks"]),
                "--export-dir", str(self.paths["spice"])
            ])
        
        elif stage == Stage.VULTGEN:
            cmd.extend([
                str(self.paths["blocks"]),
                str(self.paths["components"]),
                str(self.paths["nets"]),
                "--out-dir", str(self.paths["vultgen"]),
                "--sr", "48000"
            ])
        
        elif stage == Stage.VALIDATE:
            cmd.extend([
                str(self.paths["blocks"]),
                str(self.paths["vultgen"]),
                "--spice-dir", str(self.paths["spice"]),
                "--sr", "48000"
            ])
        
        # Adiciona args extras
        if extra_args:
            cmd.extend(extra_args)
        
        print(f"Command: {' '.join(cmd)}")
        print(f"Directory: {self.script_dir}")
        
        # Executa
        try:
            result = subprocess.run(
                cmd, 
                cwd=self.script_dir,
                capture_output=True, 
                text=True, 
                timeout=300
            )
            
            if result.stdout:
                print(result.stdout)
            if result.stderr:
                print(result.stderr, file=sys.stderr)
            
            success = result.returncode == 0
            if success:
                print(f"[OK] Stage {stage.value} completed")
            else:
                print(f"[FAIL] Stage {stage.value} failed (exit code: {result.returncode})")
            
            return success
            
        except subprocess.TimeoutExpired:
            print(f"[FAIL] Stage {stage.value} timed out (5 min)")
            return False
        except Exception as e:
            print(f"[FAIL] Stage {stage.value} error: {e}")
            return False
    
    def run_pipeline(self, start_stage: Stage = Stage.TRIAGE, 
                     end_stage: Stage = Stage.VALIDATE,
                     skip_failed: bool = False) -> bool:
        """Executa pipeline completo ou parcial"""
        start_idx = STAGE_ORDER.index(start_stage)
        end_idx = STAGE_ORDER.index(end_stage)
        
        print(f"\n{'#'*60}")
        print(f"CIRCUIT-TO-VULT PIPELINE")
        print(f"PDF: {self.pdf_path}")
        print(f"Output: {self.out_dir}")
        print(f"Stages: {start_stage.value} -> {end_stage.value}")
        print(f"{'#'*60}")
        
        all_success = True
        
        for i in range(start_idx, end_idx + 1):
            stage = STAGE_ORDER[i]
            
            # Verifica se inputs existem
            inputs_ok = True
            for inp in STAGE_INPUTS[stage]:
                if inp == "pdf":
                    if not self.pdf_path.exists():
                        print(f"  ERROR: PDF not found: {self.pdf_path}")
                        inputs_ok = False
                elif inp in ["vult_dir", "spice_dir"]:
                    if not self.paths[inp].exists():
                        print(f"  ERROR: Directory not found: {self.paths[inp]}")
                        inputs_ok = False
                else:
                    if not self.paths[inp].exists():
                        print(f"  ERROR: Input not found: {self.paths[inp]}")
                        inputs_ok = False
            
            if not inputs_ok:
                if skip_failed:
                    print(f"  Skipping {stage.value} because inputs are missing")
                    continue
                else:
                    print(f"  Missing prerequisites for {stage.value}")
                    return False
            
            success = self.run_stage(stage)
            
            if not success:
                all_success = False
                if not skip_failed:
                    print(f"\nPipeline stopped at {stage.value}")
                    return False
                else:
                    print(f"  Continuing after the failure...")
        
        print(f"\n{'#'*60}")
        if all_success:
            print(f"PIPELINE COMPLETED")
            print(f"Results directory: {self.out_dir}")
            print(f"  Vult code: {self.paths['vult']}")
            print(f"  SPICE: {self.paths['spice']}")
        else:
            print(f"PIPELINE COMPLETED WITH FAILURES")
        print(f"{'#'*60}")
        
        return all_success


def create_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="circuit2vult - PDF Schematic to Vult DSP Converter",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run the complete pipeline
  python circuit2vult.py schematic.pdf --out build/
  
  # Run extraction and component detection
  python circuit2vult.py schematic.pdf --stage extract --stage components --out build/
  
  # Resume from an intermediate stage
  python circuit2vult.py --resume build/extract.json --out build/
  
  # Generate Vult from previously identified blocks
  python circuit2vult.py --stage vultgen --out build/
        """
    )
    
    parser.add_argument("pdf", nargs="?", help="Schematic PDF")
    parser.add_argument("--out", "-o", default="build", help="Output directory")
    parser.add_argument("--stage", "-s", action="append", choices=[s.value for s in Stage],
                        help="Stage to run. Repeat for multiple stages. Default: all.")
    parser.add_argument("--start", choices=[s.value for s in Stage],
                        help="First stage in the range")
    parser.add_argument("--end", choices=[s.value for s in Stage],
                        help="Last stage in the range")
    parser.add_argument("--resume", help="Resume from an intermediate JSON file")
    parser.add_argument("--skip-failed", action="store_true", 
                        help="Continue when a stage fails")
    parser.add_argument("--list-stages", action="store_true",
                        help="List available stages and exit")
    parser.add_argument("--verbose", "-v", action="store_true",
                        help="Verbose output")
    
    return parser


def main():
    parser = create_argument_parser()
    args = parser.parse_args()
    
    if args.list_stages:
        print("Available stages:")
        for stage in STAGE_ORDER:
            print(f"  {stage.value:12} - {STAGE_DESCRIPTIONS[stage]}")
        return 0
    
    # Determina diretório do script
    script_dir = Path(__file__).parent
    
    # Modo resume
    if args.resume:
        resume_path = Path(args.resume)
        if not resume_path.exists():
            print(f"ERROR: Resume file not found: {resume_path}")
            return 1
        
        # Detecta etapa baseada no nome do arquivo
        stage_map = {
            "triage": Stage.TRIAGE,
            "extract": Stage.EXTRACT,
            "components": Stage.COMPONENTS,
            "nets": Stage.NETS,
            "repair": Stage.REPAIR,
            "blocks": Stage.BLOCKS,
        }
        
        resume_stage = Stage.TRIAGE
        for key, stage in stage_map.items():
            if key in resume_path.name:
                resume_stage = stage
                break
        
        # PDF path - tenta inferir do JSON ou usa padrão
        pdf_path = Path("monotron_DELAY_sch.pdf")
        if not pdf_path.exists():
            print("ERROR: Pass the PDF path or put a PDF in the current directory.")
            return 1
        
        out_dir = Path(args.out)
        runner = PipelineRunner(pdf_path, out_dir, script_dir)
        return 0 if runner.run_pipeline(start_stage=resume_stage, skip_failed=args.skip_failed) else 1
    
    # Modo normal - precisa de PDF
    if not args.pdf:
        print("ERROR: Supply a PDF path or use --resume.")
        parser.print_help()
        return 1
    
    pdf_path = Path(args.pdf)
    if not pdf_path.exists():
        print(f"ERROR: PDF not found: {pdf_path}")
        return 1
    
    out_dir = Path(args.out)
    runner = PipelineRunner(pdf_path, out_dir, script_dir)
    
    # Determina etapas
    if args.stage:
        stages = [Stage(s) for s in args.stage]
        # Executa cada uma individualmente
        all_ok = True
        for stage in stages:
            if not runner.run_stage(stage):
                all_ok = False
                if not args.skip_failed:
                    break
        return 0 if all_ok else 1
    
    elif args.start or args.end:
        start = Stage(args.start) if args.start else Stage.TRIAGE
        end = Stage(args.end) if args.end else Stage.VALIDATE
        return 0 if runner.run_pipeline(start, end, args.skip_failed) else 1
    
    else:
        # Run the complete pipeline
        return 0 if runner.run_pipeline(skip_failed=args.skip_failed) else 1


if __name__ == "__main__":
    sys.exit(main())