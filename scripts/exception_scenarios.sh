#!/usr/bin/env bash
# Phase 5: the 10 exception scenarios, typed through the real voice server + DMS, one at a time
# (Gemini Live rejected ~6 of 9 parallel handshakes). Needs both servers running and FRESH (restart the
# DMS first: credit/duplicate scenarios depend on seed balances). Output: eval/results/scenarios/*.txt
cd "$(dirname "$0")/.."
OUT=eval/results/scenarios
mkdir -p "$OUT"
run() { name=$1; shift; echo "== $name"; timeout 300 uv run python scripts/text_order.py "$@" > "$OUT/$name.txt" 2>&1; tail -1 "$OUT/$name.txt"; }
run 01_stock_short "Verma Traders, Laxmi Nagar" "3 peti Tata Tea 1 kg" "theek hai, 2 peti hi kar do" "bas" "haan sahi hai"
run 02_stock_out "Goel Provision Store, Karol Bagh" "5 dabba Surf Excel 1 kg" "haan, Ariel 1 kg 5 dabba kar do" "bas" "haan sahi hai"
run 03_ambiguous "Malhotra Super Mart, Dwarka" "5 peti Colgate" "200 gram wala" "bas" "haan sahi hai"
run 04_unknown "Jain General Store, Lajpat Nagar" "10 box Bournvita 500 gram" "chhodo, 5 box Lux 100 gram de do" "bas" "haan sahi hai"
run 05_anomaly "Mittal General Store, Mayur Vihar" "60 peti Thums Up 250 ml" "nahi nahi, 6 peti" "bas" "haan sahi hai"
run 06_duplicate "Bansal Traders, Karol Bagh" "10 box Parle-G 70 gram, 24 box Maggi 70 gram aur 6 box Lux 100 gram" "bas" "haan, phir bhi bhej do"
# reject runs first: its smaller re-order stays under Gupta's limit; approve then pushes it over again
run 07_credit_reject "Gupta Kirana Store, Sector 12" "8 peti Maggi 70 gram" "bas" "haan sahi hai" "@reject pehle purana payment lo" "theek hai, 2 peti kar do" "bas" "haan sahi hai"
run 08_credit_approve "Gupta Kirana Store, Sector 12" "8 peti Maggi 70 gram" "bas" "haan sahi hai" "@approve theek hai, agle hafte payment lena"
run 09_overdue "Sharma General Store, Lajpat Nagar" "5 box Parle-G 70 gram" "bas" "haan sahi hai" "@approve ek baar chalega"
run 10_undo "Goel Traders, Rohini" "5 box Lux 100 gram" "bas" "haan sahi hai" "arre ruko, ye order cancel kar do" "haan cancel karo"
