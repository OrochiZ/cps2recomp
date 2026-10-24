"""Computes the true kinematics of the special and the normal jump (8.8 fixed point)."""

fx = lambda v: v / 256.0  # 8.8 fixed -> px

print('=== 普通跳跃 ===')
v, g = fx(0x5D1), fx(0x43)
print('v0=%.3f px/f  g=%.4f px/f²  峰高=%.1f px  滞空=%.1f ticks' % (v, g, v * v / (2 * g), 2 * v / g))
print('动画相位 2+12+12=26 ticks, 峰值出现在第 %.0f tick — 滞空帧盖住差值' % (v / g))

print('\n=== 下上拳 ===')
# D0: f0 = 8 ticks crouch (AniStatCD=1 on f0; fires on f1 load where it becomes 0)
# D2 rise: f1+f2+f3 = 1+5+12 = 18 ticks, v=fx(0x500), a=+fx(0x10)
v, a = fx(0x500), fx(0x10)
z = sum(v + a * k for k in range(18))
print('上升: 18 ticks, v %.2f→%.2f px/f (反重力加速), 升高 %.0f px, 前移 %.0f px (VelX=3)'
      % (v, v + a * 17, z, 3 * 18))
# D4 plateau: FlyLeft=8 ticks, X by VelX2=2, Z frozen
print('悬停: 8 ticks (FlyLeft), Z 冻结, 前移 %.0f px (VelX2=2)' % (2 * 8))
# D4 fall: g = fx(0x90), from z, v0=0
g = fx(0x90)
import math
t = math.sqrt(2 * z / g)
print('下落: 自由落体 g=%.4f px/f², 从 %.0f px 落地需 %.1f ticks, 再前移 %.0f px'
      % (g, z, t, 2 * t))
# landing pause: FlyLeft += 0x20 per tick, wraps to 0 after 8 ticks
print('落地停顿: 8 ticks (FlyLeft 0x20 步进回绕)')
# bounce hop
v2, g2 = fx(0x38E), fx(0x38)
print('落地反弹: v=%.3f px/f g=%.4f → 弹高 %.1f px, 滞空 %.1f ticks, 再前移 %.0f px (VelX=1)'
      % (v2, g2, v2 * v2 / (2 * g2), 2 * v2 / g2, 2 * v2 / g2))
total_t = 8 + 18 + 8 + t + 8 + 2 * v2 / g2
total_x = 3 * 18 + 16 + 2 * t + 2 * v2 / g2
print('总计: 时长 ≈ %.0f ticks (%.2f s), 全程前移 ≈ %.0f px' % (total_t, total_t / 60, total_x))
print('对照: 普通跳峰高 64.6 px — 必杀升到 ~%.0f px, 比满跳还高' % z)
