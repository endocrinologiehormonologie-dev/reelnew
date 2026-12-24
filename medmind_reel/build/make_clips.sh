#!/bin/bash
# Builds 10 shot clips (1080x1920, 30fps) from stills: push-in + on-screen text.
set -e
F=/home/user/.ffpkg/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2
FONT=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
cd "$(dirname "$0")/.."
DUR=(4 3 6 7 7 10 6 6 5 4)
MAIN=("HIS ANKLE BROKE IN 2 PLACES!" "BIMALL... FRACTURE" "BIMALLEOLAR FRACTURE" "MEDIAL + LATERAL MALLEOLUS BROKEN" "DIAGNOSIS: X-RAY" "TREATMENT: ORIF" "6 WEEKS · NO WEIGHT-BEARING" "BOOT → PHYSICAL THERAPY" "HEALED IN 12 WEEKS" "FOLLOW")
SUB=("" "" "Both sides broken" "" "ORIF REQUIRED" "Plates + Screws" "" "" "" "@MEDMINDDAILY")
COL=("ffffff" "ffffff" "ffffff" "ffffff" "ffffff" "ffffff" "ffffff" "ffffff" "FFC107" "ffffff")
for i in $(seq 0 9); do
  n=$(printf %02d $((i+1))); d=${DUR[$i]}; frames=$((d*30))
  printf "%s" "${MAIN[$i]}" > build/text/main_$n.txt
  printf "%s" "${SUB[$i]}" > build/text/sub_$n.txt
  VF="scale=2160:3840,zoompan=z='1+0.15*on/$frames':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=$frames:s=1080x1920:fps=30"
  if [ $n = 10 ]; then
    VF="scale=1080:1920,setsar=1,fps=30,zoompan=z='1+0.03*on/$frames':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=$frames:s=1080x1920:fps=30"
    VF="$VF,drawtext=fontfile=$FONT:textfile=build/text/main_$n.txt:fontsize=64:fontcolor=0x00C2A8:x=(w-text_w)/2:y=1000"
    VF="$VF,drawtext=fontfile=$FONT:text='@MEDMINDDAILY':fontsize=84:fontcolor=white:x=(w-text_w)/2:y=1100"
    VF="$VF,drawtext=fontfile=$FONT:text='New medical breakdown every day':fontsize=40:fontcolor=0xBBBBBB:x=(w-text_w)/2:y=1230"
  else
    VF="$VF,drawtext=fontfile=$FONT:textfile=build/text/main_$n.txt:fontsize=84:fontcolor=0x${COL[$i]}:borderw=6:bordercolor=black:x=(w-text_w)/2:y=880"
    if [ -n "${SUB[$i]}" ]; then
      VF="$VF,drawtext=fontfile=$FONT:textfile=build/text/sub_$n.txt:fontsize=52:fontcolor=white:borderw=4:bordercolor=black:x=(w-text_w)/2:y=1000"
    fi
    VF="$VF,drawbox=x=240:y=1000:w=600:h=10:color=0xFF4D4D:t=fill:enable='gte(t,0.5)'" 
  fi
  if [ $n = 01 ]; then VF="$VF,drawbox=x=0:y=0:w=iw:h=0:t=fill"; fi
  $F -y -loglevel error -loop 1 -i images/shot_$n.png -t $d -vf "$VF,format=yuv420p" -r 30 -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p clips/clip_$n.mp4
  echo "clip $n ok ($d s)"
done
