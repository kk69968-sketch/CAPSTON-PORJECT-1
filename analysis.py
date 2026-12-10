from generate_data import build_dataset
data = build_dataset()

clusters = data["clusters"]
dark_stores = data["dark_stores"]
categories = data["categories"]
orders = data["orders"]

# --- Task 1: Day parts ---
print("=== TASK 1: DAY PARTS ===")


def day_part(hour):
    if 6 <= hour <= 10:
        return "Morning"
    elif 11 <= hour <= 15:
        return "Afternoon"
    elif 16 <= hour <= 20:
        return "Evening"
    else:
        return "Late night"


test_hours = [6, 10, 11, 15, 16, 20, 21, 23]
for h in test_hours:
    print("Hour {:02d}: {}".format(h, day_part(h)))

mismatches = 0
for o in orders:
    if o["day_part"] != day_part(o["order_hour"]):
        mismatches += 1
print("Stored day_part mismatches:", mismatches)

# --- Task 2: Look-ups and store with no orders ---
print("\n=== TASK 2: LOOK-UPS & ZERO-ORDER STORES ===")
cluster_lookup = {c["cluster_id"]: (c["cluster_name"], c["city"]) for c in clusters}
store_lookup = {}
for s in dark_stores:
    c_name, city = cluster_lookup[s["cluster_id"]]
    store_lookup[s["store_id"]] = (s["store_name"], c_name, city)

category_lookup = {cat["category_id"]: cat["category_name"] for cat in categories}

active_stores = set()
for o in orders:
    active_stores.add(o["store_id"])

for s in dark_stores:
    if s["store_id"] not in active_stores:
        print("Zero-order store: store_id={}, store_name={}".format(s["store_id"], s["store_name"]))

print("Total orders loaded:", len(orders))

# --- Task 3: Reusable statistics function ---
print("\n=== TASK 3: OVERALL SEGMENT STATS ===")


def segment_stats(rows):
    n = len(rows)
    if n == 0:
        return (0, 0.0, 0.0, 0.0, 0)
    compliant_count = 0
    total_delivery = 0
    freq = {}
    for r in rows:
        dm = r["delivery_minutes"]
        if dm <= 10:
            compliant_count += 1
        total_delivery += dm
        freq[dm] = freq.get(dm, 0) + 1

    mean_del = total_delivery / n
    sq_diff_sum = 0.0
    for r in rows:
        diff = r["delivery_minutes"] - mean_del
        sq_diff_sum += diff * diff
    std_dev = (sq_diff_sum / n) ** 0.5

    max_count = -1
    mode_val = None
    for dm, cnt in freq.items():
        if cnt > max_count or (cnt == max_count and dm < mode_val):
            max_count = cnt
            mode_val = dm

    compliance_pct = round(100.0 * compliant_count / n, 1)
    return (n, compliance_pct, round(mean_del, 2), round(std_dev, 2), mode_val)


all_stats = segment_stats(orders)
print("All orders stats (n, compliance_pct, mean_delivery, std_dev, mode):", all_stats)

flag_disagreements = 0
for o in orders:
    computed_flag = 1 if o["delivery_minutes"] <= 10 else 0
    if computed_flag != o["within_10_min"]:
        flag_disagreements += 1
print("Computed compliant flag disagreements with within_10_min:", flag_disagreements)

# --- Task 4: Segment tables ---
print("\n=== TASK 4: SEGMENT TABLES ===")

by_hour = {}
by_cluster = {}
by_category = {}
by_day_part = {}

for o in orders:
    h = o["order_hour"]
    by_hour.setdefault(h, []).append(o)

    _, c_name, _ = store_lookup[o["store_id"]]
    by_cluster.setdefault(c_name, []).append(o)

    cat_name = category_lookup[o["category_id"]]
    by_category.setdefault(cat_name, []).append(o)

    dp = o["day_part"]
    by_day_part.setdefault(dp, []).append(o)


def print_segment_table(title, grouped_dict, key_order):
    print("\n--- {} ---".format(title))
    header = "{:<30} | {:>6} | {:>12} | {:>13} | {:>8} | {:>4}".format(
        "Segment", "Orders", "Compliance %", "Mean Delivery", "Std Dev", "Mode"
    )
    print(header)
    print("-" * len(header))
    for k in key_order:
        n, comp, mean_d, sd, md = segment_stats(grouped_dict[k])
        print("{:<30} | {:>6} | {:>11.1f}% | {:>13.2f} | {:>8.2f} | {:>4}".format(
            str(k), n, comp, mean_d, sd, md
        ))


hour_keys = sorted(by_hour.keys())
print_segment_table("By Order Hour", by_hour, hour_keys)

qualifying_hours = []
for h in hour_keys:
    st = segment_stats(by_hour[h])
    if st[0] >= 100:
        qualifying_hours.append((st[1], h))

lowest_h = min(qualifying_hours)
highest_h = max(qualifying_hours)
print("Qualifying hour (>=100 orders) with lowest compliance: Hour {} ({:.1f}%)".format(lowest_h[1], lowest_h[0]))
print("Qualifying hour (>=100 orders) with highest compliance: Hour {} ({:.1f}%)".format(highest_h[1], highest_h[0]))

cluster_keys = sorted(by_cluster.keys(), key=lambda k: segment_stats(by_cluster[k])[1])
print_segment_table("By Cluster (Compliance Asc)", by_cluster, cluster_keys)

category_keys = sorted(by_category.keys(), key=lambda k: segment_stats(by_category[k])[1])
print_segment_table("By Category (Compliance Asc)", by_category, category_keys)

day_part_keys = ["Morning", "Afternoon", "Evening", "Late night"]
print_segment_table("By Day Part", by_day_part, day_part_keys)

# --- Task 5: Cells and the three bottleneck patterns ---
print("\n=== TASK 5: CELLS & BOTTLENECK PATTERNS ===")

by_cell = {}
for c in clusters:
    for dp in day_part_keys:
        by_cell[(c["cluster_name"], dp)] = []

for o in orders:
    _, c_name, _ = store_lookup[o["store_id"]]
    by_cell[(c_name, o["day_part"])].append(o)

header_cell = "{:<30} | {:<10} | {:>6} | {:>12} | {:>13} | {:>8} | {:>4}".format(
    "Cluster", "Day Part", "Orders", "Compliance %", "Mean Delivery", "Std Dev", "Mode"
)
print(header_cell)
print("-" * len(header_cell))

qualifying_cells = []
non_qualifying_cells = []

for c in clusters:
    c_name = c["cluster_name"]
    for dp in day_part_keys:
        cell_orders = by_cell[(c_name, dp)]
        n, comp, mean_d, sd, md = segment_stats(cell_orders)
        print("{:<30} | {:<10} | {:>6} | {:>11.1f}% | {:>13.2f} | {:>8.2f} | {:>4}".format(
            c_name, dp, n, comp, mean_d, sd, md
        ))
        if n >= 100:
            qualifying_cells.append((c_name, dp, n, comp))
        else:
            non_qualifying_cells.append((c_name, dp, n, comp))

print("\nNumber of qualifying cells (>=100 orders):", len(qualifying_cells))

remaining = list(qualifying_cells)
bottlenecks = []
for rank in range(1, 4):
    best_idx = 0
    for i in range(1, len(remaining)):
        if remaining[i][3] < remaining[best_idx][3]:
            best_idx = i
    chosen = remaining.pop(best_idx)
    late_cnt = 0
    for o in by_cell[(chosen[0], chosen[1])]:
        if o["delivery_minutes"] > 10:
            late_cnt += 1
    bottlenecks.append((rank, chosen[0], chosen[1], chosen[2], chosen[3], late_cnt))

print("\nTop 3 Bottleneck Patterns:")
for b in bottlenecks:
    print("Rank {}: {} | {} | Orders: {} | Compliance: {:.1f}% | Late orders: {}".format(
        b[0], b[1], b[2], b[3], b[4], b[5]
    ))

lowest_non_qual = non_qualifying_cells[0]
for item in non_qualifying_cells[1:]:
    if item[3] < lowest_non_qual[3]:
        lowest_non_qual = item
print("Lowest-compliance non-qualifying cell (<100 orders): {} | {} (Orders: {}, Compliance: {:.1f}%)".format(
    lowest_non_qual[0], lowest_non_qual[1], lowest_non_qual[2], lowest_non_qual[3]
))

# --- Task 7: Stage & category diagnosis ---
print("\n=== TASK 7: STAGE & CATEGORY DIAGNOSIS ===")

overall_pick_mean = sum(o["pick_minutes"] for o in orders) / len(orders)
overall_ride_mean = sum(o["ride_minutes"] for o in orders) / len(orders)
print("Network mean pick_minutes: {:.2f}, mean ride_minutes: {:.2f}".format(
    overall_pick_mean, overall_ride_mean
))

for b in bottlenecks:
    rank, c_name, dp, cell_n, cell_comp, late_cnt = b
    cell_orders = by_cell[(c_name, dp)]
    pick_m = sum(o["pick_minutes"] for o in cell_orders) / cell_n
    ride_m = sum(o["ride_minutes"] for o in cell_orders) / cell_n
    pick_excess = pick_m - overall_pick_mean
    ride_excess = ride_m - overall_ride_mean

    if pick_excess >= 0.5 and pick_excess > ride_excess:
        stage = "picking"
    elif ride_excess >= 0.5 and ride_excess > pick_excess:
        stage = "riding"
    else:
        stage = "neither"

    print("\nRank {} — {} ({}):".format(rank, c_name, dp))
    print("  Mean pick: {:.2f} (excess: {:+.2f} min) | Mean ride: {:.2f} (excess: {:+.2f} min) -> Stage: {}".format(
        pick_m, pick_excess, ride_m, ride_excess, stage
    ))

    cat_groups = {}
    for o in cell_orders:
        cat_name = category_lookup[o["category_id"]]
        cat_groups.setdefault(cat_name, []).append(o)

    cat_driven = False
    driven_cat = None
    for cat_name in sorted(cat_groups.keys()):
        c_rows = cat_groups[cat_name]
        if len(c_rows) >= 20:
            _, cat_comp, _, _, _ = segment_stats(c_rows)
            gap = round(cell_comp - cat_comp, 1)
            print("    Category {:<22}: n={:>3}, compliance={:>5.1f}%, gap={:>+5.1f} pp".format(
                cat_name, len(c_rows), cat_comp, gap
            ))
            if gap >= 20.0:
                cat_driven = True
                driven_cat = cat_name

    print("  category-driven: {}".format("yes" if cat_driven else "no"))
    if cat_driven:
        cat_picks = [o["pick_minutes"] for o in cell_orders if category_lookup[o["category_id"]] == driven_cat]
        other_picks = [o["pick_minutes"] for o in cell_orders if category_lookup[o["category_id"]] != driven_cat]
        print("  {} mean pick_minutes: {:.2f} vs other categories in cell mean pick_minutes: {:.2f}".format(
            driven_cat, sum(cat_picks) / len(cat_picks), sum(other_picks) / len(other_picks)
        ))

# --- Task 8: City-level decline outside the three patterns ---
print("\n=== TASK 8: CITY COMPLIANCE FALL (WEEKS 1-2 VS WEEKS 7-8) ===")

bottleneck_set = {(b[1], b[2]) for b in bottlenecks}

for city in ["Mumbai", "Bengaluru"]:
    all_w12 = []
    all_w78 = []
    out_w12 = []
    out_w78 = []
    for o in orders:
        _, c_name, o_city = store_lookup[o["store_id"]]
        if o_city != city:
            continue
        in_bn = (c_name, o["day_part"]) in bottleneck_set
        if o["order_week"] in (1, 2):
            all_w12.append(o)
            if not in_bn:
                out_w12.append(o)
        elif o["order_week"] in (7, 8):
            all_w78.append(o)
            if not in_bn:
                out_w78.append(o)

    n_all_12, comp_all_12, _, _, _ = segment_stats(all_w12)
    n_all_78, comp_all_78, _, _, _ = segment_stats(all_w78)
    fall_all = round(comp_all_12 - comp_all_78, 1)

    n_out_12, comp_out_12, _, _, _ = segment_stats(out_w12)
    n_out_78, comp_out_78, _, _, _ = segment_stats(out_w78)
    fall_out = round(comp_out_12 - comp_out_78, 1)

    print("\nCity: {}".format(city))
    print("  All orders     -> W1-2: n={}, comp={:.1f}% | W7-8: n={}, comp={:.1f}% | Fall: {:.1f} pp".format(
        n_all_12, comp_all_12, n_all_78, comp_all_78, fall_all
    ))
    print("  Outside top 3  -> W1-2: n={}, comp={:.1f}% | W7-8: n={}, comp={:.1f}% | Fall: {:.1f} pp".format(
        n_out_12, comp_out_12, n_out_78, comp_out_78, fall_out
    ))