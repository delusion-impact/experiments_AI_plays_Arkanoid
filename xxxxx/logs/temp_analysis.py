import json
import os
from collections import Counter

# Правильный абсолютный путь относительно корня проекта
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data_path = os.path.join(base_dir, "ai", "ai", "analysis", "all_game_results.json")
data = json.load(open(data_path, "r", encoding="utf-8"))
total = len(data)
wins = sum(1 for d in data if d.get("success", False))
losses = total - wins

out = []
out.append("=== ОБЩАЯ СТАТИСТИКА ===")
out.append(
    f"Total: {total}, Wins: {wins}, Losses: {losses}, Winrate: {wins/total*100:.1f}%"
)
out.append("")

out.append("=== LAST 12 GAMES ===")
last12 = data[-12:]
w12 = sum(1 for d in last12 if d.get("success", False))
l12 = 12 - w12
for i, d in enumerate(last12, 1):
    s = "WIN" if d.get("success", False) else "LOSS"
    out.append(
        f'{i:2}. {s:6} | Score: {d.get("final_score",0):3} | Bricks: {d.get("final_bricks_remaining",0):2} | Time: {d.get("game_duration",0):6.1f}s'
    )
out.append(f"Last12: Wins={w12}, Losses={l12}, Winrate={w12/12*100:.1f}%")
out.append("")

out.append("=== LOSSES BY BRICKS REMAINING ===")
losses_data = [d for d in data if not d.get("success", False)]
bricks_counter = Counter(d.get("final_bricks_remaining", 0) for d in losses_data)
for bricks, count in sorted(bricks_counter.items()):
    out.append(
        f"  {bricks:2} bricks: {count:3} losses ({count/len(losses_data)*100:.1f}%)"
    )
out.append("")

out.append("=== LOSSES BY SCORE RANGE ===")
score_ranges = {"0-10": 0, "11-20": 0, "21-30": 0, "31-40": 0, "41-49": 0, "50": 0}
for d in losses_data:
    s = d.get("final_score", 0)
    if s <= 10:
        score_ranges["0-10"] += 1
    elif s <= 20:
        score_ranges["11-20"] += 1
    elif s <= 30:
        score_ranges["21-30"] += 1
    elif s <= 40:
        score_ranges["31-40"] += 1
    elif s < 50:
        score_ranges["41-49"] += 1
    else:
        score_ranges["50"] += 1
for rng, cnt in score_ranges.items():
    if cnt > 0:
        out.append(f"  Score {rng}: {cnt} losses ({cnt/len(losses_data)*100:.1f}%)")
out.append("")

out.append("=== RECENT TRENDS ===")
r50 = data[-50:]
w50 = sum(1 for d in r50 if d.get("success", False))
out.append(f"Last 50: Wins={w50}, Winrate={w50/50*100:.1f}%")
r20 = data[-20:]
w20 = sum(1 for d in r20 if d.get("success", False))
out.append(f"Last 20: Wins={w20}, Winrate={w20/20*100:.1f}%")
r100 = data[-100:]
w100 = sum(1 for d in r100 if d.get("success", False))
out.append(f"Last 100: Wins={w100}, Winrate={w100/100*100:.1f}%")
out.append("")

# Consecutive losses analysis
out.append("=== CONSECUTIVE LOSSES (ALL TIME) ===")
max_consec = 0
cur_consec = 0
for d in data:
    if not d.get("success", False):
        cur_consec += 1
        max_consec = max(max_consec, cur_consec)
    else:
        cur_consec = 0
out.append(f"Max consecutive losses: {max_consec}")
out.append("")

# Avg duration for wins vs losses
win_durations = [d.get("game_duration", 0) for d in data if d.get("success", False)]
loss_durations = [
    d.get("game_duration", 0) for d in data if not d.get("success", False)
]
avg_win_dur = sum(win_durations) / len(win_durations) if win_durations else 0
avg_loss_dur = sum(loss_durations) / len(loss_durations) if loss_durations else 0
out.append("=== DURATION ANALYSIS ===")
out.append(f"Avg win duration: {avg_win_dur:.1f}s")
out.append(f"Avg loss duration: {avg_loss_dur:.1f}s")
out.append("")

# Duplicate losses detection (same score+bricks+similar time)
out.append("=== DUPLICATE LOSS PAIRS ===")
dup_count = 0
for i in range(len(losses_data) - 1):
    d1 = losses_data[i]
    d2 = losses_data[i + 1]
    if (
        d1.get("final_score") == d2.get("final_score")
        and d1.get("final_bricks_remaining") == d2.get("final_bricks_remaining")
        and abs(d1.get("game_duration", 0) - d2.get("game_duration", 0)) < 1.0
    ):
        dup_count += 1
        out.append(
            f'  Pair: Score={d1.get("final_score")}, Bricks={d1.get("final_bricks_remaining")}, '
            f'Time1={d1.get("game_duration", 0):.2f}, Time2={d2.get("game_duration", 0):.2f}'
        )
out.append(f"Total duplicate pairs: {dup_count}")

import os

# Создаем директорию если она не существует
os.makedirs(os.path.dirname("./analysis_output.txt") or ".", exist_ok=True)

with open("./analysis_output.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("Analysis complete - see logs/analysis_output.txt")
