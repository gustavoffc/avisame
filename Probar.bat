@echo off
rem Muestra lo que Avisame te mandaria hoy, sin mandar ni guardar nada.
cd /d "%~dp0"
chcp 65001 >nul
if not exist avisos.toml copy plantilla\avisos.toml avisos.toml >nul
echo Revisando lo que pediste en avisos.toml...
echo.
set PYTHON=python
where py >nul 2>nul && set PYTHON=py -3
%PYTHON% -m avisame avisos.toml --mostrar
echo.
pause
