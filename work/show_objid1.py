# -*- coding: utf-8 -*-
"""ObjId1/ObjId0 初始化: 找 OBJ26 = N*4 的定义表地址与 NameId 写入"""
import sys
sys.stdout.reconfigure(encoding='utf-8')
src = open(r'G:\wof\wt1\wof_cs\src\Cps1MiscObjRuntime.cs', encoding='utf-8').read()
i = src.find('ObjId1_A00_初始化_对应ASM_22180')
print(src[i:i+5000])
