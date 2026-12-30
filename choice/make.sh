#!/bin/bash
# bash choice/make.sh ID  -> out/final.mp4, out/sheet.jpg   (plates must be in pl/)
set -e
I=choice/items/$1.json; SET=$(python3 -c "import json;print(json.load(open('$I'))['set'])"); python3 choice/tools.py voice $I vo; mkdir -p out; C=$(nproc)
join() {   # one file, about -14 LUFS, no peak over -1.5 dB
  ls p*.mp4 | sort | sed "s/^/file /" > l.txt; I_=$(ffmpeg -hide_banner -i mix.wav -af ebur128 -f null - 2>&1 | grep "I:" | tail -1 | grep -oE "\-?[0-9.]+" | head -1); G=$(python3 -c "print(round(max(-6,min(12,-13.7-($I_))),2))"); echo "loudness $I_ gain $G"
  ffmpeg -v error -y -f concat -i l.txt -i mix.wav -af "aresample=192000,volume=${G}dB,alimiter=limit=0.82:level=false:attack=2:release=60,aresample=48000" -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart $1; }
if [ "$SET" = car ]; then
  mkdir -p w/sv; cp vo/* w/sv/; for m in night red teal nobelt mask; do cp pl/car_$m.png w/$m.png; done; cp choice/car_film.py w/; cd w
  python3 car_film.py sound; python3 car_film.py st; seq 0 60 1000 | xargs -P$C -I{} sh -c 'python3 car_film.py part {} $(({}+60)) > /dev/null'; find . -name 'p*.mp4' -size -2k -delete; cp sheet.jpg ../out/; join ../out/final.mp4; cd ..
else
  F="python3 choice/film.py $I pl vo out"; N=$($F info | cut -d' ' -f1); $F sound; $F st
  seq 0 60 $((N-1)) | xargs -P$C -I{} sh -c "$F part {} \$(({}+60)) > /dev/null"
  cd out; join final.mp4; cd ..
fi
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 out/final.mp4); echo "length $D"; python3 -c "assert 16<$D<45,'odd length'"
ffmpeg -hide_banner -i out/final.mp4 -af volumedetect -vf blackdetect=d=0.5 -f null - 2>&1 | grep -E "mean_volume|max_volume|black_start" || true
