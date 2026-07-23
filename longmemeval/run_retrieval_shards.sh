#!/bin/sh
# Sharded retrieval: same LOCALAPPDATA sandbox per shard as ingest, one shared outdir.
cd /c/Users/dbl1000/benchmarks/longmemeval || exit 1
for i in 0 1 2 3 4 5; do
  LOCALAPPDATA="C:\\Users\\dbl1000\\benchmarks\\longmemeval\\shard_home_$i" \
    python harness2.py retrieve longmemeval_s_cleaned.json "shard_0$i" retrieval3 \
    > "retrieve_shard_$i.log" 2>&1 &
done
wait
echo "RETRIEVAL DONE"
ls retrieval3 | wc -l
