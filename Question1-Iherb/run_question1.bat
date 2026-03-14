@echo off
cd /d %~dp0
echo Running Question 1 - iHerb Data Quality Analysis...
py -3 advanced_quality_validator.py
py -3 iherb_data_quality_analysis.py
pause
