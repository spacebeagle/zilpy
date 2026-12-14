-- zilrt/exits.lua: 出口の種類と位置の定数 (ZilRuntime.py の zilrt/exits.py の定数と同じ)。
-- 入口の ZilRuntime.lua が、すべてのモジュールに共通の環境 (表) の中で読み込む。

ZG._declare("UEXIT", function() return 1 end)
ZG._declare("NEXIT", function() return 2 end)
ZG._declare("FEXIT", function() return 3 end)
ZG._declare("CEXIT", function() return 4 end)
ZG._declare("DEXIT", function() return 5 end)
ZG._declare("REXIT", function() return 0 end)
ZG._declare("NEXITSTR", function() return 0 end)
ZG._declare("FEXITFCN", function() return 0 end)
ZG._declare("CEXITFLAG", function() return 1 end)
ZG._declare("CEXITSTR", function() return 1 end)
ZG._declare("DEXITOBJ", function() return 1 end)
ZG._declare("DEXITSTR", function() return 1 end)
