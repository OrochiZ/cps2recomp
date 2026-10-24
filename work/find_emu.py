import glob
import os

seen = set()
for pat in (r'D:\Test\FbaHarnessBin\*.exe', r'D:\Test\FbaSrc\bin\*.exe',
            r'D:\Test\FbaSrc\*.exe', r'D:\Test\Mame037Src\*.exe', r'D:\Test\Mame037Src\**\mame*.exe',
            r'D:\Test\*.exe', r'D:\Test\FbnSrc\*.exe'):
    for f in glob.glob(pat, recursive=True):
        if f.lower() not in seen:
            seen.add(f.lower())
            print('%-60s %8d  %s' % (f, os.path.getsize(f),
                                      __import__('time').strftime('%m-%d %H:%M', __import__('time').localtime(os.path.getmtime(f)))))
print('total', len(seen))
