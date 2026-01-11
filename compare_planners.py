#!/usr/bin/env python3
"""
Script de comparaison entre le planificateur Monte Carlo Random Walk et ASP (A* PDDL4J)
Auteur: Montanier Pablo
Date: 11/01/2026
"""

import os
import subprocess
import re
import json
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
import sys
from datetime import datetime

class PlannerBenchmark:
    def __init__(self, project_path=".", timeout=30):
        """
        Initialise le benchmark.
        
        Args:
            project_path: Chemin vers le dossier racine du projet
            timeout: Timeout en secondes pour chaque problème
        """
        self.project_path = Path(project_path)
        self.timeout = timeout
        self.results = {}
        
        # Configuration des chemins
        self.classpath = f"classes{os.pathsep}lib/pddl4j-4.0.0.jar"
        self.benchmark_base = self.project_path / "src" / "test" / "resources" / "benchmarks" / "pddl"
        
        # Mapping des domaines vers leurs chemins
        self.domain_paths = {
            'blocks': 'ipc2000/blocks/strips-typed',
            'depot': 'ipc2002/depots/strips-automatic',
            'gripper': 'ipc1998/gripper/strips',
            'logistics': 'ipc2000/logistics/strips-typed'
        }
        
    def compile_planners(self):
        """
        Compile les planificateurs ASP et MonteCarlo.
        """
        print(f"\n{'='*70}")
        print("COMPILATION DES PLANIFICATEURS")
        print(f"{'='*70}\n")
        
        try:
            cmd = [
                "javac",
                "-d", "classes",
                "-cp", "lib/pddl4j-4.0.0.jar",
                "src/fr/uga/pddl4j/examples/asp/ASP.java",
                "src/fr/uga/pddl4j/examples/asp/MonteCarlo.java",
                "src/fr/uga/pddl4j/examples/asp/Node.java"
            ]
            
            print("Commande de compilation:")
            print(" ".join(cmd))
            print()
            
            result = subprocess.run(
                cmd,
                cwd=self.project_path,
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0:
                print("ERREUR DE COMPILATION:")
                print(result.stderr)
                return False
            
            print("Compilation réussie!\n")
            return True
            
        except Exception as e:
            print(f"Erreur lors de la compilation: {str(e)}")
            return False
    
    def find_problems(self, domain_name):
        """
        Trouve tous les fichiers de problèmes pour un domaine donné.
        
        Args:
            domain_name: Nom du domaine (blocks, depot, gripper, logistics)
            
        Returns:
            Liste de tuples (domain_file, problem_file)
        """
        if domain_name not in self.domain_paths:
            print(f"Attention: Domaine {domain_name} non reconnu")
            return []
        
        pddl_dir = self.benchmark_base / self.domain_paths[domain_name]
        
        if not pddl_dir.exists():
            print(f"Attention: Le dossier {pddl_dir} n'existe pas")
            return []
        
        # Chercher le fichier de domaine
        domain_file = pddl_dir / "domain.pddl"
        if not domain_file.exists():
            print(f"Attention: Fichier domain.pddl non trouvé dans {pddl_dir}")
            return []
        
        # Chercher tous les fichiers de problèmes (p01.pddl, p02.pddl, etc.)
        problem_files = sorted(pddl_dir.glob("p*.pddl"))
        
        problems = [(str(domain_file), str(pf)) for pf in problem_files]
        print(f"Trouvé {len(problems)} problèmes pour {domain_name}")
        
        return problems
    
    def run_asp(self, domain_file, problem_file):
        """
        Execute le planificateur ASP (A*) sur un problème.
        
        Returns:
            dict: {'runtime': float, 'makespan': int, 'success': bool, 'error': str}
        """
        try:
            cmd = [
                "java",
                "-cp", self.classpath,
                "fr.uga.pddl4j.examples.asp.ASP",
                domain_file,
                problem_file,
                "-e", "FAST_FORWARD",
                "-w", "1.2",
                "-t", str(self.timeout)
            ]
            
            problem_name = Path(problem_file).stem
            print(f"  Exécution ASP: {problem_name}...", end=" ", flush=True)
            
            result = subprocess.run(
                cmd,
                cwd=self.project_path,
                capture_output=True,
                text=True,
                timeout=self.timeout + 10
            )
            
            output = result.stdout + result.stderr
            
            # Parser la sortie pour extraire runtime et makespan
            runtime = self._extract_runtime(output)
            makespan = self._extract_makespan(output)
            success = self._check_success(output, makespan)
            
            # Bug fix: si pas de solution trouvée (makespan = -1), utiliser le timeout comme runtime
            if not success or makespan <= 0:
                runtime = self.timeout

            if success:
                print(f"✓ (runtime: {runtime:.2f}s, makespan: {makespan})")
            else:
                print(f"✗ (échec)")
            
            return {
                'runtime': runtime,
                'makespan': makespan,
                'success': success,
                'error': None,
                'output': output
            }
            
        except subprocess.TimeoutExpired:
            print(f"✗ (timeout)")
            return {
                'runtime': self.timeout,
                'makespan': -1,
                'success': False,
                'error': 'timeout',
                'output': ''
            }
        except Exception as e:
            print(f"✗ (erreur: {str(e)})")
            return {
                'runtime': -1,
                'makespan': -1,
                'success': False,
                'error': str(e),
                'output': ''
            }
    
    def run_montecarlo(self, domain_file, problem_file):
        """
        Execute le planificateur Monte Carlo sur un problème.
        
        Returns:
            dict: {'runtime': float, 'makespan': int, 'success': bool, 'error': str}
        """
        try:
            cmd = [
                "java",
                "-cp", self.classpath,
                "fr.uga.pddl4j.examples.asp.MonteCarlo",
                domain_file,
                problem_file,
                "-e", "FAST_FORWARD",
                "-nw", "2000",  # NUM_WALK
                "-lw", "10",    # LENGTH_WALK
                "-m", "7",     # MAX_STEPS
                "-t", str(self.timeout)
            ]
            
            problem_name = Path(problem_file).stem
            print(f"  Exécution Monte Carlo: {problem_name}...", end=" ", flush=True)
            
            result = subprocess.run(
                cmd,
                cwd=self.project_path,
                capture_output=True,
                text=True,
                timeout=self.timeout + 10
            )
            
            output = result.stdout + result.stderr
            
            # Parser la sortie
            runtime = self._extract_runtime(output)
            makespan = self._extract_makespan(output)
            success = self._check_success(output, makespan)
            
            # Bug fix: si pas de solution trouvée (makespan = -1), utiliser le timeout comme runtime
            if not success or makespan <= 0:
                runtime = self.timeout

            if success:
                print(f"✓ (runtime: {runtime:.2f}s, makespan: {makespan})")
            else:
                print(f"✗ (échec)")
            
            return {
                'runtime': runtime,
                'makespan': makespan,
                'success': success,
                'error': None,
                'output': output
            }
            
        except subprocess.TimeoutExpired:
            print(f"✗ (timeout)")
            return {
                'runtime': self.timeout,
                'makespan': -1,
                'success': False,
                'error': 'timeout',
                'output': ''
            }
        except Exception as e:
            print(f"✗ (erreur: {str(e)})")
            return {
                'runtime': -1,
                'makespan': -1,
                'success': False,
                'error': str(e),
                'output': ''
            }
    
    def _check_success(self, output, makespan):
        """Vérifie si le problème a été résolu avec succès."""
        # Bug fix: makespan = -1 signifie pas de solution trouvée
        if makespan <= 0:
            return False

        success_indicators = [
            "problem solved",
            "solution found",
            "plan found",
            "found plan"
        ]
        
        output_lower = output.lower()
        return any(indicator in output_lower for indicator in success_indicators) or makespan > 0
    
    def _extract_runtime(self, output):
        """Extrait le temps d'exécution de la sortie."""
        # Chercher spécifiquement "total time" dans les statistiques PDDL4J
        # Format: "0,15 seconds total time" ou "0.15 seconds total time"
        match = re.search(r'(\d+[,\.]\d+)\s+seconds\s+total\s+time', output, re.IGNORECASE)
        if match:
            time_str = match.group(1).replace(',', '.')  # Remplacer virgule par point
            return float(time_str)
        
        # Fallback: chercher d'autres patterns
        patterns = [
            r"total[- ]time[\s:]+(\d+[,\.]\d*)",
            r"searching[\s:]+(\d+[,\.]\d*)\s*seconds",
            r"search[- ]time[\s:]+(\d+[,\.]\d*)"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, output, re.IGNORECASE)
            if match:
                time_str = match.group(1).replace(',', '.')
                return float(time_str)
        
        return -1
    
    def _extract_makespan(self, output):
        """Extrait le makespan (longueur du plan) de la sortie."""
        # Compter les lignes d'actions dans le plan (format PDDL4J: "00: (action) [0]")
        # Chercher après "found plan as follows:"
        plan_section = re.search(r'found plan as follows:(.*?)(?:time spent|$)', output, re.DOTALL | re.IGNORECASE)
        if plan_section:
            plan_text = plan_section.group(1)
            # Compter les lignes qui commencent par un numéro suivi de ":"
            action_lines = re.findall(r'^\s*\d+:\s+\(', plan_text, re.MULTILINE)
            if action_lines:
                return len(action_lines)
        
        # Fallback: autres patterns
        patterns = [
            r"plan[- ]length[\s:]+(\d+)",
            r"makespan[\s:]+(\d+)",
            r"solution[- ]length[\s:]+(\d+)"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, output, re.IGNORECASE)
            if match:
                return int(match.group(1))
        
        return -1
    
    def benchmark_domain(self, domain_name):
        """
        Execute le benchmark sur un domaine complet.
        
        Args:
            domain_name: Nom du domaine
        """
        print(f"\n{'='*70}")
        print(f"Benchmark du domaine: {domain_name.upper()}")
        print(f"{'='*70}")
        
        problems = self.find_problems(domain_name)
        
        if not problems:
            print(f"Aucun problème trouvé pour {domain_name}")
            return
        
        domain_results = {
            'ASP': [],
            'MonteCarlo': []
        }
        
        for domain_file, problem_file in problems:
            problem_name = Path(problem_file).stem
            
            print(f"\nProblème: {problem_name}")
            
            # Exécuter ASP
            asp_result = self.run_asp(domain_file, problem_file)
            domain_results['ASP'].append({
                'problem': problem_name,
                **asp_result
            })
            
            # Exécuter Monte Carlo
            mc_result = self.run_montecarlo(domain_file, problem_file)
            domain_results['MonteCarlo'].append({
                'problem': problem_name,
                **mc_result
            })
        
        self.results[domain_name] = domain_results
    
    def save_results(self, output_file="benchmark_results.json"):
        """Sauvegarde les résultats en JSON."""
        # Créer une copie sans les outputs (trop volumineux)
        results_to_save = {}
        for domain, data in self.results.items():
            results_to_save[domain] = {}
            for planner, problems in data.items():
                results_to_save[domain][planner] = []
                for p in problems:
                    p_copy = {k: v for k, v in p.items() if k != 'output'}
                    results_to_save[domain][planner].append(p_copy)
        
        with open(output_file, 'w') as f:
            json.dump(results_to_save, f, indent=2)
        print(f"\n Résultats sauvegardés dans {output_file}")
    
    def load_results(self, input_file="benchmark_results.json"):
        """Charge les résultats depuis un fichier JSON."""
        with open(input_file, 'r') as f:
            self.results = json.load(f)
        print(f" Résultats chargés depuis {input_file}")
    
    def generate_plots(self, output_dir="plots"):
        """
        Génère tous les graphiques de comparaison.
        
        Args:
            output_dir: Dossier de sortie pour les graphiques
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(exist_ok=True)
        
        print(f"\n{'='*70}")
        print("GÉNÉRATION DES GRAPHIQUES")
        print(f"{'='*70}\n")
        
        for domain_name, domain_data in self.results.items():
            # Récupérer les données
            asp_data = domain_data['ASP']
            mc_data = domain_data['MonteCarlo']

            # Trier les problèmes par difficulté ASP (runtime)
            # Les problèmes non résolus (success = False ou makespan <= 0) sont à la fin
            sorted_indices = sorted(range(len(asp_data)),
                                   key=lambda i: (not (asp_data[i]['success'] and asp_data[i]['makespan'] > 0),
                                                 asp_data[i]['runtime']))

            # Réorganiser les données
            problems = [asp_data[i]['problem'] for i in sorted_indices]

            # Pour le runtime : None si non résolu (pour le graphique)
            asp_runtimes = [asp_data[i]['runtime'] if (asp_data[i]['success'] and asp_data[i]['makespan'] > 0) else None
                           for i in sorted_indices]
            mc_runtimes = [mc_data[i]['runtime'] if (mc_data[i]['success'] and mc_data[i]['makespan'] > 0) else None
                          for i in sorted_indices]

            # Pour le makespan : None si non résolu
            asp_makespans = [asp_data[i]['makespan'] if (asp_data[i]['success'] and asp_data[i]['makespan'] > 0) else None
                            for i in sorted_indices]
            mc_makespans = [mc_data[i]['makespan'] if (mc_data[i]['success'] and mc_data[i]['makespan'] > 0) else None
                           for i in sorted_indices]
            
            # Graphique 1: Runtime (avec indication des échecs)
            self._plot_comparison(
                problems, asp_runtimes, mc_runtimes,
                title=f"{domain_name.upper()} - Runtime Comparison",
                ylabel="Runtime (seconds)",
                output_file=output_dir / f"{domain_name}_runtime.png",
                show_failures=True
            )
            
            # Graphique 2: Makespan (sans les échecs)
            self._plot_comparison(
                problems, asp_makespans, mc_makespans,
                title=f"{domain_name.upper()} - Makespan Comparison",
                ylabel="Makespan (number of actions)",
                output_file=output_dir / f"{domain_name}_makespan.png",
                show_failures=False
            )
        
        print(f"\n✅ Graphiques générés dans le dossier {output_dir}/")
    
    def _plot_comparison(self, problems, asp_values, mc_values, title, ylabel, output_file, show_failures=False):
        """
        Crée un graphique de comparaison.

        Args:
            show_failures: Si True, montre les échecs en rouge avec la valeur du timeout
        """
        fig, ax = plt.subplots(figsize=(14, 7))
        
        x = np.arange(len(problems))
        width = 0.35
        
        if show_failures:
            # Pour les runtimes, afficher les échecs en timeout
            asp_plot = [v if v is not None else self.timeout for v in asp_values]
            mc_plot = [v if v is not None else self.timeout for v in mc_values]

            # Couleurs : bleu/orange pour succès, rouge pour échec
            asp_colors = ['steelblue' if v is not None else 'darkred' for v in asp_values]
            mc_colors = ['coral' if v is not None else 'darkred' for v in mc_values]

            # Barres avec couleurs conditionnelles
            for i in range(len(problems)):
                ax.bar(x[i] - width/2, asp_plot[i], width, color=asp_colors[i], alpha=0.8)
                ax.bar(x[i] + width/2, mc_plot[i], width, color=mc_colors[i], alpha=0.8)

            # Légende personnalisée
            from matplotlib.patches import Patch
            legend_elements = [
                Patch(facecolor='steelblue', alpha=0.8, label='ASP (A*) - Résolu'),
                Patch(facecolor='coral', alpha=0.8, label='Monte Carlo - Résolu'),
                Patch(facecolor='darkred', alpha=0.8, label='Non résolu (timeout)')
            ]
            ax.legend(handles=legend_elements, fontsize=11, loc='upper left')
        else:
            # Pour les makespans, ne pas afficher les échecs
            asp_plot = [v if v is not None else 0 for v in asp_values]
            mc_plot = [v if v is not None else 0 for v in mc_values]

            # Barres
            bars1 = ax.bar(x - width/2, asp_plot, width, label='ASP (A*)',
                          color='steelblue', alpha=0.8)
            bars2 = ax.bar(x + width/2, mc_plot, width, label='Monte Carlo',
                          color='coral', alpha=0.8)

            ax.legend(fontsize=11, loc='upper left')

        # Étiquettes et titre
        ax.set_xlabel('Problems (ordered by ASP difficulty)', fontsize=12, fontweight='bold')
        ax.set_ylabel(ylabel, fontsize=12, fontweight='bold')
        ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
        ax.set_xticks(x)
        ax.set_xticklabels(problems, rotation=45, ha='right', fontsize=9)
        ax.grid(axis='y', alpha=0.3, linestyle='--')
        
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"  ✓ Graphique sauvegardé: {output_file.name}")
    
    def print_summary(self):
        """Affiche un résumé des résultats."""
        print(f"\n{'='*70}")
        print("RÉSUMÉ DES RÉSULTATS")
        print(f"{'='*70}\n")
        
        overall_asp_solved = 0
        overall_mc_solved = 0
        overall_total = 0
        
        for domain_name, domain_data in self.results.items():
            print(f"\n{domain_name.upper()}:")
            print("-" * 50)
            
            asp_data = domain_data['ASP']
            mc_data = domain_data['MonteCarlo']
            
            # Statistiques ASP (seulement les problèmes réellement résolus avec makespan > 0)
            asp_solved = sum(1 for r in asp_data if r['success'] and r['makespan'] > 0)
            asp_runtimes = [r['runtime'] for r in asp_data if r['success'] and r['makespan'] > 0]
            asp_makespans = [r['makespan'] for r in asp_data if r['success'] and r['makespan'] > 0]
            asp_avg_runtime = np.mean(asp_runtimes) if asp_runtimes else 0
            asp_avg_makespan = np.mean(asp_makespans) if asp_makespans else 0
            
            # Statistiques Monte Carlo (seulement les problèmes réellement résolus avec makespan > 0)
            mc_solved = sum(1 for r in mc_data if r['success'] and r['makespan'] > 0)
            mc_runtimes = [r['runtime'] for r in mc_data if r['success'] and r['makespan'] > 0]
            mc_makespans = [r['makespan'] for r in mc_data if r['success'] and r['makespan'] > 0]
            mc_avg_runtime = np.mean(mc_runtimes) if mc_runtimes else 0
            mc_avg_makespan = np.mean(mc_makespans) if mc_makespans else 0
            
            total_problems = len(asp_data)
            overall_total += total_problems
            overall_asp_solved += asp_solved
            overall_mc_solved += mc_solved
            
            print(f"  Total de problèmes: {total_problems}")
            print(f"\n  ASP (A*):")
            print(f"    - Problèmes résolus: {asp_solved}/{total_problems} ({100*asp_solved/total_problems:.1f}%)")
            if asp_runtimes:
                print(f"    - Runtime moyen: {asp_avg_runtime:.3f}s")
            if asp_makespans:
                print(f"    - Makespan moyen: {asp_avg_makespan:.1f}")
            
            print(f"\n  Monte Carlo:")
            print(f"    - Problèmes résolus: {mc_solved}/{total_problems} ({100*mc_solved/total_problems:.1f}%)")
            if mc_runtimes:
                print(f"    - Runtime moyen: {mc_avg_runtime:.3f}s")
            if mc_makespans:
                print(f"    - Makespan moyen: {mc_avg_makespan:.1f}")
            
            # Comparaison
            print(f"\n  Comparaison:")
            if asp_solved > mc_solved:
                print(f"    ✓ ASP résout {asp_solved - mc_solved} problèmes de plus")
            elif mc_solved > asp_solved:
                print(f"    ✓ Monte Carlo résout {mc_solved - asp_solved} problèmes de plus")
            else:
                print(f"    = Les deux résolvent le même nombre de problèmes")
            
            if asp_avg_runtime > 0 and mc_avg_runtime > 0:
                if asp_avg_runtime < mc_avg_runtime:
                    speedup = mc_avg_runtime / asp_avg_runtime
                    print(f"    ✓ ASP est {speedup:.2f}x plus rapide en moyenne")
                else:
                    speedup = asp_avg_runtime / mc_avg_runtime
                    print(f"    ✓ Monte Carlo est {speedup:.2f}x plus rapide en moyenne")
            
            if asp_avg_makespan > 0 and mc_avg_makespan > 0:
                if asp_avg_makespan < mc_avg_makespan:
                    ratio = mc_avg_makespan / asp_avg_makespan
                    print(f"    ✓ ASP produit des plans {ratio:.2f}x plus courts")
                else:
                    ratio = asp_avg_makespan / mc_avg_makespan
                    print(f"    ✓ Monte Carlo produit des plans {ratio:.2f}x plus courts")
        
        # Statistiques globales
        print(f"\n{'='*70}")
        print("STATISTIQUES GLOBALES")
        print(f"{'='*70}\n")
        print(f"Total de problèmes testés: {overall_total}")
        print(f"ASP (A*) a résolu: {overall_asp_solved}/{overall_total} ({100*overall_asp_solved/overall_total:.1f}%)")
        print(f"Monte Carlo a résolu: {overall_mc_solved}/{overall_total} ({100*overall_mc_solved/overall_total:.1f}%)")


def main():
    """Fonction principale."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Compare les performances de ASP (A*) et Monte Carlo Random Walk",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples d'utilisation:
  # Lancer le benchmark complet
  python compare_planners.py
  
  # Spécifier un timeout différent (en secondes)
  python compare_planners.py --timeout 60
  
  # Tester seulement certains domaines
  python compare_planners.py --domains blocks gripper
  
  # Charger des résultats existants sans réexécuter
  python compare_planners.py --load-results benchmark_results.json
        """
    )
    parser.add_argument(
        "--project-path",
        type=str,
        default=".",
        help="Chemin vers le dossier racine du projet (défaut: .)"
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="Timeout en secondes par problème (défaut: 30)"
    )
    parser.add_argument(
        "--domains",
        type=str,
        nargs="+",
        default=["blocks", "depot", "gripper", "logistics"],
        help="Domaines à tester (défaut: blocks depot gripper logistics)"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="plots",
        help="Dossier de sortie pour les graphiques (défaut: plots)"
    )
    parser.add_argument(
        "--load-results",
        type=str,
        help="Charger les résultats depuis un fichier JSON au lieu de réexécuter"
    )
    parser.add_argument(
        "--save-results",
        type=str,
        default="benchmark_results.json",
        help="Fichier pour sauvegarder les résultats (défaut: benchmark_results.json)"
    )
    parser.add_argument(
        "--no-compile",
        action="store_true",
        help="Ne pas compiler les planificateurs (suppose qu'ils sont déjà compilés)"
    )
    
    args = parser.parse_args()
    
    # Créer le benchmark
    benchmark = PlannerBenchmark(
        project_path=args.project_path,
        timeout=args.timeout
    )
    
    if args.load_results:
        # Charger les résultats existants
        benchmark.load_results(args.load_results)
    else:
        # Compiler les planificateurs
        if not args.no_compile:
            if not benchmark.compile_planners():
                print("\n Échec de la compilation. Arrêt du benchmark.")
                return 1
        
        # Exécuter les benchmarks
        print(f"\n{'='*70}")
        print(f"BENCHMARK DES PLANIFICATEURS")
        print(f"{'='*70}")
        print(f"Timeout: {args.timeout}s par problème")
        print(f"Domaines: {', '.join(args.domains)}")
        print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        for domain in args.domains:
            try:
                benchmark.benchmark_domain(domain)
            except KeyboardInterrupt:
                print("\n  Benchmark interrompu par l'utilisateur")
                break
            except Exception as e:
                print(f"\n Erreur lors du benchmark de {domain}: {str(e)}")
                continue
        
        # Sauvegarder les résultats
        benchmark.save_results(args.save_results)
    
    # Générer les graphiques
    benchmark.generate_plots(args.output_dir)
    
    # Afficher le résumé
    benchmark.print_summary()
    
    print(f"\n{'='*70}")
    print("BENCHMARK TERMINÉ")
    print(f"{'='*70}\n")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())