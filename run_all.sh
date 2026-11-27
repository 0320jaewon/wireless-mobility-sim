#!/bin/bash
set -e

echo "[1/20] run_experiment.py"
python run_experiment.py

echo "[2/20] single_run.py"
python single_run.py

echo "[3/20] bar_chart_snapshot.py"
python bar_chart_snapshot.py

echo "[4/20] statistical_test.py"
python statistical_test.py

echo "[5/20] scalability_benchmark.py"
python scalability_benchmark.py

echo "[6/20] scalability_csv.py"
python scalability_csv.py

echo "[7/20] visualize_topology.py"
python visualize_topology.py

echo "[8/20] make_topology_figure_large.py"
python make_topology_figure_large.py

echo "[9/20] report_figures.py"
python report_figures.py

echo "[10/20] final_experiment.py"
python final_experiment.py

echo "[11/20] ablation_experiment.py"
python ablation_experiment.py

echo "[12/20] robustness_experiment.py"
python robustness_experiment.py

echo "[13/20] run_ai_v2_comparison.py (D단계)"
python run_ai_v2_comparison.py

echo "[14/20] run_timesteps_sweep.py (E단계)"
python run_timesteps_sweep.py

echo "[15/20] run_final30.py (F단계, final_experiment.py의 final_raw.csv 필요)"
python run_final30.py

echo "[16/20] run_verified_comparison.py (G-2단계)"
python run_verified_comparison.py

echo "[17/20] run_paging_radius_sweep.py (G-3단계)"
python run_paging_radius_sweep.py

echo "[18/20] run_h_registered_experiment.py (H2단계, run_final30.py의 final30_summary.csv 필요)"
python run_h_registered_experiment.py

echo "[19/20] run_h_lu_extend.py (마무리 LU 확장, run_h_registered_experiment.py의 lu_sweep.csv 필요)"
python run_h_lu_extend.py

echo "[20/20] pytest"
pytest tests/ -v

echo "전체 재생성 완료"
