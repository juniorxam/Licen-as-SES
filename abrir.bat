@echo off
title Sistema de Licencas
color 0A

echo.
echo SISTEMA DE LICENÇAS - INICIANDO
echo.

REM Encontrar porta livre
set PORT=8501
:check_port
netstat -an | find ":%PORT%" >nul
if not errorlevel 1 (
    echo Porta %PORT% em uso...
    set /a PORT+=1
    if %PORT% GTR 8600 (
        echo Nenhuma porta livre encontrada!
        set PORT=8501
    ) else (
        goto check_port
    )
)

echo Usando porta: %PORT%
echo.

REM Verificar se porta 8501 esta livre para redirecionar
netstat -an | find ":8501" >nul
if errorlevel 1 (
    echo DICA: Porta 8501 esta livre para uso futuro
)

echo Iniciando sistema...
echo URL: http://localhost:%PORT%
echo Usuario: admin
echo Senha: admin123
echo.

REM Primeiro inicia o Streamlit em background
start /B cmd /c "python -m streamlit run app.py --server.port %PORT% --server.headless true"

REM Esperar um pouco para o servidor iniciar
echo Aguardando servidor iniciar...
timeout /t 5 /nobreak >nul

REM Agora abre o navegador (apenas uma vez)
start "" http://localhost:%PORT%

echo.
echo Servidor iniciado na porta %PORT%
echo.
echo Para abrir novamente: http://localhost:%PORT%
echo Para parar: Pressione CTRL+C
echo.

REM Manter a janela aberta
pause