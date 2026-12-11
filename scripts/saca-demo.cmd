@echo off
rem Startet die Demo der Oberflaeche in WSL2 (kein API-Key, kein Netzwerk).
wsl -d Ubuntu-24.04 -- bash -lc "cd /mnt/f/Modding/saca && ~/.venvs/saca/bin/saca demo"
