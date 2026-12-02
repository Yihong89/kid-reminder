# 奥数专区 tools/math-olympiad/

孩子做错的奥数题重做模块。只有两种题型：选择题（`mcq`，A–E）和填空题（`fill_blank`）。

跟英语错题最大的不同：**服务器不判分**。家长 2026-12-01 的原话是「不需要你做题，你只要把
题目和答案截图保存好就可以了……让孩子自己做，做完之后对照老师笔记对答案。然后他自评算错
还是算对」。所以题面和老师的手写解答都是卷子上的裁图，孩子在 mac App 里做完题点开答案图
对照，然后自己点「我做对了 / 我做错了」，服务器只记 `attempts / correct_count / wrong_count /
wrong_streak` 这几个数。抽题永远按 `correct_count` 升序（"每次按正确数最低的抽"），只有家长
能在后台「移出错题本」，答对了不会自动掉出去。

## 机器上装了什么

- `crop_questions.py` — 从扫描版 PDF 上把每道题裁成两张图：题面 + 老师手写解答。
  用 PyMuPDF（本机是 `import pymupdf`，不是 `fitz`）+ numpy，**不需要** poppler / tesseract。
- `import_json.mjs` — 把「裁图清单 + 手抄题干 + 答案」那份 JSON POST 给 `/api/math/questions/batch`。
- `import-decamp2026d1.json` — 2026 DEC Camp Day 1 那 10 道错题（题号 5,7,9,11,16,17,19,20,21,23）。
- `import-decamp2026d2.json` — 2026 DEC Camp Day 2 那 8 道错题（题号 8,9,13,17,19,21,22,23）。
  这份是内容不是工具，**不入库**（.gitignore 里挡了）。
- `test_grading.mjs` / `test_api.mjs` — 判分函数和 API 的自测，见下面「跑测试」。

## 下一份卷子怎么进来

```bash
# 0) 家长发来的两份 PDF（没答案的 BLANK + 有老师手写解答的 SOLUTION）拷成一个可写副本
mkdir -p /tmp/aoshu && cp ~/Downloads/"xxx(BLANK).pdf" /tmp/aoshu/blank.pdf \
                          ~/Downloads/"xxx(Solution).pdf" /tmp/aoshu/sol.pdf

# 1) 先看每页切成几块、绿色题号圆点几个，两个数应当页页相等
python3 ~/kidreminder/tools/math-olympiad/crop_questions.py --blank /tmp/aoshu/blank.pdf --probe

# 2) 确认第一页第一题是第几题（--first-number），然后正式裁错题。
#    --ans-force 是这份卷子人工核对后定下来的（见下面「裁图的边界」第 6 条）；
#    新卷子先不带它裁一遍，人工看完再决定要不要加。
python3 ~/kidreminder/tools/math-olympiad/crop_questions.py \
    --blank /tmp/aoshu/blank.pdf --sol /tmp/aoshu/sol.pdf \
    --first-number 1 --only 5,7,9,11,16,17,19,20,21,23 \
    --prefix decamp2026d1 --outdir /tmp/aoshu/crops --images-dir ~/kidreminder/math-images \
    --ans-force "q17=430"

# Day 2（2026-12-02，错题 8,9,13,17,19,21,22,23）同一套命令，换了 --only / --prefix，
# 放宽的是 Q13：--ans-force "q13=575"
python3 ~/kidreminder/tools/math-olympiad/crop_questions.py --blank blank.pdf --sol sol.pdf \
    --first-number 1 --only 8,9,13,17,19,21,22,23 --prefix decamp2026d2 --outdir crops --dpi 200 \
    --ans-force "q13=575"

# 3) 出图后一定人工看一遍再录：把 crops/*.png 拼成 contact sheet 读一遍，
#    核三件事 —— 题号对不对、题面里有没有混进老师的红字、答案图里最终答案有没有被切掉。
#    （Q23 的「=2602」正好压在下一题题号那一行上，靠 --ans-allow 那两行才没切掉。）

# 4) 抄题干和答案进 JSON（照老师板书写，看不准的标 needsReview: true，不要自己算完改数），
#    先 dry-run 再导入
ADMIN_PIN=1056 node ~/kidreminder/tools/math-olympiad/import_json.mjs \
    ~/kidreminder/tools/math-olympiad/import-decamp2026d1.json --dry-run
ADMIN_PIN=1056 node ~/kidreminder/tools/math-olympiad/import_json.mjs \
    ~/kidreminder/tools/math-olympiad/import-decamp2026d1.json
```

导入按 `sourceRef` 幂等：重跑同一份 JSON 只更新内容字段，孩子已经攒下的 `correct_count`
不动；文字答案或答案图这次留空的，沿用库里旧的（`COALESCE(NULLIF(?,''), …)`）。

## 裁图的边界（家长 2026-12-01 指出「有些题目的答案切割得不好，把别的题目答案也混进去了」之后重做的）

1. **题块边界按整行空白切，不按颜色切。** 早先用「左边绿色题号圆点」定位，三题一页的
   页面上会漏掉一个（题号被图形压住就检测不到），改成 ≥40pt 的整行空白分段之后 11 页
   25 道题全部对上；绿色圆点只留着交叉核对块数（`⚠ 题块数和题号数不一致` 就是要人看一眼）。
2. **两份 PDF 的坐标能直接共用**（同一套排版，逐页题号位置差不到 1pt），所以答案图用题面
   的同一块 y 范围，只是 x 从整页宽取（老师的字会写到左边距外）。
3. **上沿卡在题号圆点顶边再往下 1pt**（`y_top = badge + 1`）。圆点往下长，往下这 1pt 肉眼
   看不出来；但上一题那一行的下伸部分（g/p/y 的尾巴，还有老师写在页边空白里的上一题解答）
   正好压在圆点顶边上，多留 2pt 就会在裁图开头挂半行上一题的字 —— Q16 开头挂着 Q15 的
   「x = 0.6 ∴ 40% off」紫边就是这么来的。圆点左边手写的选项字母（Q5 的「B」）跟圆点同高，
   裁完还在。
4. **答案裁图的下界看「老师多写出来的彩色墨」，不看固定长度。** 老师的笔是蓝/红/紫，印刷体
   是黑的，两份 PDF 同一行的彩色像素相减，正的就是手写（`hand_rows()`）；绿色题号圆点两份
   都有，相减自动抵消。窗口是 [本题题号, 下一题题号 + `--ans-allow`]，取窗口里最后一行手写
   作为下界。越过下一题题号只留 30pt（约两行）：老师把最终答案挤在下一题题号那一行上是常态
   （Q23 的 `=2602` 就是），两行够；而下一题自己的解答一律写在它题干下面 60pt 开外，两行
   绝对够不着 —— 所以**正文里**不会框进别的题的解答，最多带出下一题一行题干。之前用固定
   `--ans-tail 44pt` 的时候，十道里有六道把下一题的题干框进来了。
   （这条当时以为把「混进别的题答案」堵死了，其实没堵全：左边那一栏还漏着，见第 8 条。）
5. **不要用「遇到空白就收手」找下界。** 老师的解答常常写在题干下面很远的空白处（Q17 的
   5×5 表格、Q23 的竖式都是），中间隔着整段印刷题干，一收手就把最终答案切没（试过，Q23
   只剩题干）。
6. **被切掉的那道单独放宽，别改默认值。** `--ans-force "q13=575"`（PDF 点）手工指定下界，
   重跑带着它就不会丢，清单 JSON 里也留着这道题的号。手工指定的值是【突破】自动窗口硬顶的
   —— 那个硬顶本来就是猜的（下一题题号 + 两行），老师的解答写到更下面时只能人工放行。
   早先这里写的是 `min(…, y_ans_cap)`，于是 `--ans-force q17=430` 被默默夹回硬顶：参数改了、
   图没变、半个字的提示都没有，查了半天才发现是这行把参数吃掉了。现在放行会打一句「已放行」。
   需要放宽的实例：Day 1 Q17（5×5 表格写在 Q18 题干下面）、Day 2 Q13（老师算完 `= 2/5`
   又在下一行补了个 `= 0.4`，那行落在硬顶下面 17pt）。
7. **手写一直写到硬顶时工具会喊 `⚠`，喊完必须人工看一眼 —— 但喊了不等于切错了。**
   Day 1 Q9 和 Q20 都喊了，看图才知道：Q9 底下那些蓝线是 Q10 给 "red, yellow and blue"
   三个词画的着重线，Q20 底下是 Q21 的竖式，都属下一题，硬顶停在原地是对的。
   **答案有没有被切只能看图，不能看这个警告。**
8. **越过下一题题号之后，左边那一栏的字算下一题的。** 老师在每题题号圆点**左边**那一栏里
   手写正确选项的字母 —— Day 2 Q9 是个大红「D」，量出来占 x 35~71pt、y 268~291pt，比它
   自己的圆点还低半行。整栏求和就会把这个「D」当成上一题 Q8 的最后一行手写，于是 Q8 的答案
   图里挂着 Q9 的答案 —— 家长说的「把别的题目答案也混进去了」有这么一种。
   修法是 `badge_box()` 先量出圆点的 x 范围（整份卷子版式一致，取第一页即可，两份卷子都量出
   58.0~79.1pt），再把下一题题号那一行往下、`x < 圆点右边 + 6pt` 的列挖掉才数手写
   （`--badge-dy` 默认 8pt 起）。**只能挖到圆点右边为止**：老师正文常常从 x≈70pt 起笔，
   整列砍掉会把解答本身切掉。题号那一行往下本来就是下一题的地盘，所以是「往上 dy 起一路挖到
   底」，不是对称的一段 —— 一开始按 ±16pt 做对称窗，正好漏掉字母的下半截，裁图一个字没变，
   白折腾一轮。`badge_box` 里两个坑：页眉那个 Think Academy logo 也是绿的（最右能到 200pt
   开外），所以只收宽度 12~34pt 的连续绿段（圆点的尺寸）；算像素对应多少 pt 时要用**裁出来
   那条窄片**的宽度，用整页宽会把绿块放大两倍多，圆点就掉出自己的筛子外面。
   这一条改完，Day 1 已入库的 10 道里有 6 道（Q5/Q7/Q11/Q17/Q21/Q23）瘦了 7~84pt，逐张
   比对过下边缘：自己的最终答案一个没少（`≡ 7`、`1u = 400`、`x = 86`、5×5 表格、
   `try 98715 ✓`、压在 Q24 那行的 `=2602` 全在），去掉的都是下一题的题干行和选项字母。
9. **裁完拼 contact sheet 人工看一遍**，别看清单里的数字 —— 数字看上去都"正常"，混进
   半道题是看不出来的。老题重裁更要这么比：把新旧两张的下边缘并排放，才看得出瘦掉那截
   到底是谁的字。

题号本身是 `--first-number` 顺推的，裁出来的图自带题号圆点，人工看一眼就能验，比认字可靠。

## 判分与自测

`/api/math/sessions/:id/items/:itemId/submit` 里那套机器判分（分数 `3/4` = 0.75、`" / "` 分隔
多个可接受答案、π 认 3.14 和 22/7 但不认 3.1、带单位的 "36 平方厘米" 认 36）是给后台和以后
手工录题用的，正常流程走 `.../selfmark`。改了判分函数就跑：

```bash
/Users/robot/nodejs/bin/node ~/kidreminder/tools/math-olympiad/test_grading.mjs   # 42 条判分用例
/Users/robot/nodejs/bin/node ~/kidreminder/tools/math-olympiad/test_api.mjs       # 起临时库跑端到端
```

`test_api.mjs` 自己起服务器、端口跟着时间戳走（上次跑崩留下的孤儿进程占着旧端口会测到旧代码），
用的是**临时库**，不会碰 `~/kidreminder/kidreminder.db`。反过来：手动 curl 冒烟测试是打真库的，
测完记得把 `attempts / correct_count` 复位、把测试场次删掉，否则题库里会出现"孩子没做却已经
答对过"的题，最该练的那几道反而排不到。

## 什么不入库

`.gitignore` 里挡住了 `backend/math-images/`、`tools/math-olympiad/crops/` 和
`import-decamp*.json`：营地卷子是 Think Academy 的版权内容，图里还有老师的手写字和孩子
自己的作答，跟 `backend/science-images/`、`backend/epaper-images/` 一样只留在机器上。
工具和这份 README 才进仓库。
