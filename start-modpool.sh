#!/bin/bash
MODPOOL_DIR="/mnt/nas-nfs/Games/Minecraft/Modpool"
PORT=8085

# Csak akkor indítja el, ha még nem fut ezen a porton
if ! ss -tuln | grep -q ":$PORT "; then
  echo "Modpool HTTP szerver indítása a $PORT porton..."
  nohup python3 -m http.server $PORT --directory "$MODPOOL_DIR" > /tmp/modpool-http.log 2>&1 &
else
  echo "A Modpool HTTP szerver már fut a $PORT porton."
fi