import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import time
import random
import os
from collections import deque
import json

# ====== FIXED GRID ======
random.seed(42)
np.random.seed(42)

grid_set = np.array([
    ['B', 'R', 'R', 'R', 'B'],
    ['R', 'R', 'R', 'B', 'B'],
    ['B', 'R', 'R', 'R', 'B'],
    ['B', 'R', 'R', 'R', 'B'],
    ['R', 'R', 'B', 'R', 'R']
])

print("Grid:")
for row in grid_set:
    print(' '.join(row))
print(f"\nR: {np.sum(grid_set == 'R')}, B: {np.sum(grid_set == 'B')}")

# ====== CONNECTIVITY ======
def is_properly_connected(cells):
    if not cells: return False
    cells = list(cells)
    start = cells[0]
    visited = set()
    queue = deque([start])
    while queue:
        r, c = queue.popleft()
        if (r, c) in visited: continue
        visited.add((r, c))
        for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
            nr, nc = r + dr, c + dc
            if (nr, nc) in cells and (nr, nc) not in visited:
                queue.append((nr, nc))
    return len(visited) == len(cells)

# ====== SOLVER WITH WIN STATS ======
def find_all_solutions(grid, target_side, district_size=5):
    rows, cols = 5, 5
    num_districts = 5
    needed_wins = 3
    
    all_cells = [(r, c) for r in range(rows) for c in range(cols)]
    
    print("\nGenerating connected sets...")
    all_sets = []
    for start in all_cells:
        queue = [(start, {start})]
        while queue:
            cell, current_set = queue.pop(0)
            if len(current_set) == district_size:
                if is_properly_connected(current_set):
                    all_sets.append(frozenset(current_set))
                continue
            if len(current_set) > district_size: continue
            
            frontier = set()
            for r, c in current_set:
                for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < rows and 0 <= nc < cols:
                        neighbor = (nr, nc)
                        if neighbor not in current_set:
                            frontier.add(neighbor)
            for cell in frontier:
                new_set = current_set | {cell}
                if is_properly_connected(new_set):
                    queue.append((cell, new_set))
    
    all_sets = list(set(all_sets))
    print(f"Found {len(all_sets)} connected sets")
    
    solutions = []
    win_counts = {3: 0, 4: 0, 5: 0}
    solution_details = []  # Store (solution, win_count)
    
    def backtrack(remaining, chosen, depth=0):
        if depth == num_districts:
            if not remaining:
                wins = 0
                for district in chosen:
                    r_count = sum(1 for (r,c) in district if grid[r][c] == 'R')
                    winner = 'R' if r_count > 2.5 else 'B'
                    if winner == target_side:
                        wins += 1
                
                if wins >= needed_wins:
                    solution = [list(d) for d in chosen]
                    solutions.append(solution)
                    win_counts[wins] += 1
                    solution_details.append((solution, wins))
            return
        
        if not remaining: return
        
        start_cell = next(iter(remaining))
        for region in all_sets:
            if start_cell not in region: continue
            if not region.issubset(remaining): continue
            
            overlap = False
            for chosen_set in chosen:
                if region & chosen_set:
                    overlap = True
                    break
            if overlap: continue
            
            backtrack(remaining - region, chosen + [region], depth + 1)
    
    print("Searching for solutions...")
    start_time = time.time()
    backtrack(set(all_cells), [])
    elapsed = time.time() - start_time
    
    print(f"\nSearch time: {elapsed:.2f}s")
    print(f"Total solutions: {len(solutions)}")
    
    return solutions, win_counts, solution_details

# ====== COMPLETE EXPORT ======
def export_complete(grid, solutions, win_counts, solution_details, target_side, export_dir):
    """Export everything: images, HTML, stats, etc."""
    
    if not os.path.exists(export_dir):
        os.makedirs(export_dir)
    
    print(f"\n📁 Exporting to: {export_dir}")
    
    # ====== 1. SAVE METADATA ======
    metadata = {
        'grid': grid.tolist(),
        'target_side': target_side,
        'total_solutions': len(solutions),
        'win_distribution': win_counts,
        'r_cells': int(np.sum(grid == 'R')),
        'b_cells': int(np.sum(grid == 'B')),
        'export_time': time.strftime('%Y-%m-%d %H:%M:%S')
    }
    
    with open(os.path.join(export_dir, 'metadata.json'), 'w') as f:
        json.dump(metadata, f, indent=2)
    
    # Save grid as CSV
    np.savetxt(os.path.join(export_dir, 'grid.csv'), grid, fmt='%s', delimiter=',')
    
    # ====== 2. CREATE GRID IMAGE ======
    fig, ax = plt.subplots(figsize=(6, 6))
    rows, cols = 5, 5
    for r in range(rows):
        for c in range(cols):
            color = 'red' if grid[r][c] == 'R' else 'blue'
            rect = mpatches.Rectangle((c, 4-r), 1, 1,
                                     facecolor=color, alpha=0.8,
                                     edgecolor='black', linewidth=2)
            ax.add_patch(rect)
            ax.text(c + 0.5, 4.5 - r, grid[r][c],
                   ha='center', va='center', fontweight='bold',
                   fontsize=14, color='white')
    ax.set_xlim(0, 5)
    ax.set_ylim(0, 5)
    ax.set_aspect('equal')
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title(f"Original Grid\nR: {np.sum(grid=='R')}, B: {np.sum(grid=='B')}", 
                 fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(os.path.join(export_dir, '00_original_grid.png'), dpi=150, bbox_inches='tight')
    plt.close()
    
    # ====== 3. ASK HOW MANY TO EXPORT ======
    print(f"\nFound {len(solutions)} total solutions")
    if len(solutions) > 100:
        print("Warning: Exporting all will create many files.")
        while True:
            try:
                max_export = input(f"How many to export? (1-{len(solutions)}, Enter for 100): ").strip()
                if max_export == '':
                    max_export = 100
                    break
                max_export = int(max_export)
                if 1 <= max_export <= len(solutions):
                    break
                print(f"Please enter 1-{len(solutions)}")
            except:
                print("Invalid input")
    else:
        max_export = len(solutions)
    
    solutions_to_export = solution_details[:max_export]
    
    # ====== 4. CREATE SOLUTION IMAGES ======
    print(f"\n📸 Creating {len(solutions_to_export)} solution images...")
    
    colors = ['#FF9999', '#99FF99', '#9999FF', '#FFFF99', '#FF99FF']
    
    for idx, (solution, wins) in enumerate(solutions_to_export):
        fig, ax = plt.subplots(figsize=(6, 6))
        
        # Create solution grid
        sol_grid = np.full((5, 5), -1, dtype=int)
        for d_idx, district in enumerate(solution):
            for r, c in district:
                sol_grid[r, c] = d_idx
        
        # Draw districts
        for r in range(5):
            for c in range(5):
                district = sol_grid[r, c]
                if district != -1:
                    color = colors[district % len(colors)]
                    rect = mpatches.Rectangle((c, 4-r), 1, 1,
                                             facecolor=color, alpha=0.7,
                                             edgecolor='black', linewidth=2)
                    ax.add_patch(rect)
                ax.text(c + 0.5, 4.5 - r, grid[r][c],
                       ha='center', va='center', fontweight='bold', fontsize=14)
        
        # Draw boundaries
        for d_idx, district in enumerate(solution):
            district_set = set(district)
            for r, c in district:
                x, y = c, 4-r
                for dr, dc, side in [(-1,0,'top'), (1,0,'bottom'), (0,-1,'left'), (0,1,'right')]:
                    nr, nc = r + dr, c + dc
                    neighbor_in_same = (nr, nc) in district_set
                    if not neighbor_in_same:
                        if side == 'top': ax.plot([x, x+1], [y+1, y+1], 'k-', linewidth=3)
                        elif side == 'bottom': ax.plot([x, x+1], [y, y], 'k-', linewidth=3)
                        elif side == 'left': ax.plot([x, x], [y, y+1], 'k-', linewidth=3)
                        elif side == 'right': ax.plot([x+1, x+1], [y, y+1], 'k-', linewidth=3)
        
        ax.set_xlim(0, 5)
        ax.set_ylim(0, 5)
        ax.set_aspect('equal')
        ax.set_xticks([])
        ax.set_yticks([])
        
        # Win badge color
        win_color = {3: '#FF9800', 4: '#4CAF50', 5: '#2196F3'}.get(wins, '#9E9E9E')
        
        ax.set_title(f"Solution {idx+1}\n{target_side} wins {wins}/5 districts", 
                     fontsize=14, fontweight='bold', color=win_color)
        
        plt.tight_layout()
        plt.savefig(os.path.join(export_dir, f'solution_{idx+1:03d}.png'), 
                   dpi=150, bbox_inches='tight')
        plt.close()
        
        if (idx + 1) % 10 == 0:
            print(f"   Created {idx + 1} images...")
    
    # ====== 5. CREATE HTML VIEWER ======
    print("🌐 Creating HTML viewer...")
    
    html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Gerrymandering - {target_side} Solutions</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }}
        .header {{ 
            background: linear-gradient(45deg, #1a237e, #4a148c);
            color: white; 
            padding: 25px; 
            border-radius: 10px; 
            margin-bottom: 20px;
        }}
        .stats-box {{ 
            background: white; 
            padding: 20px; 
            border-radius: 10px; 
            margin-bottom: 20px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        .solutions-grid {{ 
            display: flex; 
            flex-wrap: wrap; 
            gap: 20px; 
            justify-content: center;
        }}
        .solution-card {{ 
            background: white; 
            border-radius: 10px; 
            padding: 15px; 
            width: 300px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            transition: transform 0.2s;
            text-align: center;
        }}
        .solution-card:hover {{ 
            transform: translateY(-5px); 
            box-shadow: 0 6px 12px rgba(0,0,0,0.15);
        }}
        .solution-card img {{ 
            width: 100%; 
            border-radius: 5px; 
            border: 2px solid #ddd;
        }}
        .win-badge {{
            display: inline-block;
            padding: 5px 12px;
            border-radius: 15px;
            color: white;
            font-weight: bold;
            margin: 5px;
        }}
        .win-3 {{ background: #FF9800; }}  /* Orange */
        .win-4 {{ background: #4CAF50; }}  /* Green */
        .win-5 {{ background: #2196F3; }}  /* Blue */
        .download-btn {{
            display: inline-block;
            background: #2196F3;
            color: white;
            padding: 8px 16px;
            text-decoration: none;
            border-radius: 5px;
            margin-top: 10px;
        }}
        .download-btn:hover {{ background: #1976D2; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Gerrymandering Analysis Report</h1>
        <h2>5×5 Grid | Target: {target_side} Majority</h2>
        <p>Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}</p>
    </div>
    
    <div class="stats-box">
        <h3>📊 Statistics</h3>
        <div style="display: flex; gap: 30px; flex-wrap: wrap;">
            <div>
                <h4>Grid Composition</h4>
                <p>🔴 R cells: {np.sum(grid == 'R')} ({np.sum(grid == 'R')/25*100:.1f}%)</p>
                <p>🔵 B cells: {np.sum(grid == 'B')} ({np.sum(grid == 'B')/25*100:.1f}%)</p>
            </div>
            <div>
                <h4>Results</h4>
                <p>Total solutions: <strong>{len(solutions)}</strong></p>
                <p>Showing: <strong>{len(solutions_to_export)}</strong> solutions</p>
            </div>
            <div>
                <h4>Win Distribution</h4>
                <p><span class="win-badge win-3">3 wins</span>: {win_counts[3]} solutions</p>
                <p><span class="win-badge win-4">4 wins</span>: {win_counts[4]} solutions</p>
                <p><span class="win-badge win-5">5 wins</span>: {win_counts[5]} solutions</p>
            </div>
        </div>
        <img src="00_original_grid.png" alt="Original Grid" style="max-width: 300px; margin-top: 15px;">
    </div>
    
    <h2>🎯 All Solutions ({len(solutions_to_export)} shown)</h2>
    
    <div class="solutions-grid">
"""
    
    # Add solution cards
    for idx, (solution, wins) in enumerate(solutions_to_export):
        win_class = f"win-{wins}"
        html += f"""
        <div class="solution-card">
            <h3>Solution {idx+1}</h3>
            <div class="win-badge {win_class}">{target_side} wins {wins}/5</div>
            <img src="solution_{idx+1:03d}.png" alt="Solution {idx+1}">
            <p>
                <a href="solution_{idx+1:03d}.png" class="download-btn" download>
                    Download PNG
                </a>
            </p>
        </div>
        """
    
    html += f"""
    </div>
</body>
</html>"""
    
    with open(os.path.join(export_dir, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(html)
    
# ====== MAIN ======
def main():
    print("="*60)
    print("GERRYMANDERING SOLVER - 5x5 GRID")
    print("="*60)
    
    # Choose R or B
    while True:
        target = input("\nSolve for R or B? ").strip().upper()
        if target in ['R', 'B']:
            break
        print("Please enter R or B")
    
    print(f"\nTarget: {target} majority")
    print(f"Grid has: R={np.sum(grid_set == 'R')}, B={np.sum(grid_set == 'B')}")
    
    # Run solver
    solutions, win_counts, solution_details = find_all_solutions(grid_set, target, 5)
    
    if not solutions:
        print("\n❌ No solutions found!")
        return
    
    print(f"\n✅ Found {len(solutions)} solutions")
    print(f"\n📈 Win distribution:")
    print(f"   {target} wins 3/5 districts: {win_counts[3]} solutions")
    print(f"   {target} wins 4/5 districts: {win_counts[4]} solutions")
    print(f"   {target} wins 5/5 districts: {win_counts[5]} solutions")
    
    # Export
    export = input(f"\n💾 Export results? (y/n): ").strip().lower()
    if export == 'y':
        usb_folder = f"E:\\Gerrymandering_{target}_Solutions"  # Direct to USB
        export_complete(grid_5x5, solutions, win_counts, solution_details, target, usb_folder)
    else:
        print("Export cancelled.")

if __name__ == "__main__":
    main()
