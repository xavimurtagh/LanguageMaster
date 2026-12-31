# About 6.8 GB of open recordings (CC BY-SA 4.0 and CC BY 4.0). Never commit them.
W=${TONGUE_WORK:-/tmp/tongue}; mkdir -p "$W/data"
for r in colombian argentinian chilean; do for f in $(curl -s "https://huggingface.co/api/datasets/ylacombe/google-$r-spanish/tree/main?recursive=true" | python3 -c "import json,sys;[print(x['path']) for x in json.load(sys.stdin) if x['path'].endswith('parquet')]"); do o=$W/data/$r-$(echo $f|tr / -); echo "$o https://huggingface.co/datasets/ylacombe/google-$r-spanish/resolve/main/$f"; done; done | xargs -P 4 -L1 sh -c 'curl -sfL --retry 3 -o "$0" "$1" || echo FAIL $0'
curl -sfL -o "$W/data/ls.parquet" https://huggingface.co/datasets/openslr/librispeech_asr/resolve/main/clean/validation/0000.parquet
