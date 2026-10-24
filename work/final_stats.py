"""Final evidence-tier statistics for the merged wofj translation."""

import csv
import os

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'wofj', 'ghidra_export')

routines = [r for r in csv.reader(open(os.path.join(out, 'routines.csv'))) if r[0] != 'routine_address_hex']
r_exec = sum(1 for r in routines if r[1] == '1')
print('routines: %d  executed-verified %d (%.0f%%)  static-only %d'
      % (len(routines), r_exec, 100 * r_exec / len(routines), len(routines) - r_exec))

code = [r for r in csv.reader(open(os.path.join(out, 'code_covered.csv'))) if r[0] != 'instruction_address_hex']
c_exec = sum(1 for r in code if r[1] == '1')
above = [r for r in code if int(r[0], 16) > 0x610AC]
below = [r for r in code if int(r[0], 16) <= 0x610AC and r[1] == '0']
print('instructions: %d  executed %d  never-executed %d (of those: %d above the recordings\' reach, %d inside it)'
      % (len(code), c_exec, len(code) - c_exec, len(above), len(below)))

g = [r for r in csv.reader(open(os.path.join(out, 'guesses.csv'))) if r[0] != 'guessed_address_hex']
g_exec = sum(1 for r in g if r[1] == '1')
g_in = sum(1 for r in g if r[2] == '1')
print('current guesses: %d  executed %d  in final translation %d' % (len(g), g_exec, g_in))
