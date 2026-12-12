import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False

# Hinh 3.11 - RQ1
fig, ax = plt.subplots(figsize=(7.5, 3.6))
arms = ['hybrid', 'vision-first']
vals = [0.28, 0.24]
bars = ax.bar(arms, vals, color=['#2C3E50', '#7FB3D5'], edgecolor='black')
ax.set_ylim(0, 0.5)
ax.set_ylabel('Pass rate')
ax.set_title('RQ1: hybrid vs vision-first (50 slots, 25/arm)')
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width() / 2, v + 0.01, f'{v:.2f}', ha='center', fontsize=11)
ax.text(0.5, 0.44, 'diff 0.2; 95% CI [0.0, 0.6]; p = 0.65', ha='center', fontsize=9,
       transform=ax.transAxes, bbox=dict(facecolor='white', edgecolor='gray'))
fig.tight_layout()
fig.savefig('h3_11_rq1.png', dpi=150)
plt.close(fig)

# Hinh 3.12 - RQ2
fig, ax = plt.subplots(figsize=(7.5, 3.6))
cats = ['correct heal', 'refusal', 'false heal']
vals = [5, 5, 0]
bars = ax.bar(cats, vals, color=['#27AE60', '#E67E22', '#C0392B'], edgecolor='black')
ax.set_ylim(0, 7)
ax.set_ylabel('Slots per arm')
ax.set_title('RQ2: healing per arm (60 slots, 15 calls, twins 20/20 refuse)')
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width() / 2, v + 0.1, str(v), ha='center', fontsize=11)
fig.tight_layout()
fig.savefig('h3_12_rq2.png', dpi=150)
plt.close(fig)

# Hinh 3.13 - RQ3
fig, ax = plt.subplots(figsize=(7.5, 4.0))
arms = ['cascade', 'healing', 'llm', 'static', 'strict']
oracle = [10, 10, 4, 5, 5]
product = [0, None, None, 10, None]
x = range(len(arms))
b1 = ax.bar([i - 0.2 for i in x], oracle, width=0.4, label='oracle /10', color='#2C3E50', edgecolor='black')
ax.set_xticks(list(x))
ax.set_xticklabels(arms)
ax.set_ylim(0, 12)
ax.set_ylabel('Slots correct /10')
ax.set_title('RQ3: oracle vs product pass (50 slots, 181 calls)')
for i, v in enumerate(oracle):
    ax.text(i - 0.2, v + 0.15, str(v), ha='center', fontsize=10)
ax.text(0, 0.5, 'product 0\n(gate strict)', ha='center', fontsize=8, color='red')
ax.text(3, 10.5, 'product 10\nfalse pass 5/5', ha='center', fontsize=8, color='red')
ax.legend()
fig.tight_layout()
fig.savefig('h3_13_rq3.png', dpi=150)
plt.close(fig)
print('charts done')
