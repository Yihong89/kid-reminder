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
  这份是内容不是工具，**不入库**（.gitignore 里挡了）。
- `test_grading.mjs` / `test_api.mjs` — 判分函数和 API 的自测，见下面「跑测试」。

## 下一份卷子怎么进来

```bash
# 0) 家长发来的两份 PDF（没答案的 BLANK + 有老师手写解答的 SOLUTION）拷成一个可写副本
mkdir -p /tmp/aoshu && cp ~/Downloads/"xxx(BLANK).pdf" /tmp/aoshu/blank.pdf \
                          ~/Downloads/"xxx(Solution).pdf" /tmp/aoshu/sol.pdf

# 1) 先看每页切成几块、绿色题号圆点几个，两个数应当页页相等
python3 ~/kidreminder/tools/math-olympiad/crop_questions.py --blank /tmp/aoshu/blank.pdf --probe

# 2) 确认第一页第一题是第几题（--first-number），然后正式裁错题
python3 ~/kidreminder/tools/math-olympiad/crop_questions.py \
    --blank /tmp/aoshu/blank.pdf --sol /tmp/aoshu/sol.pdf \
    --first-number 1 --only 5,7,9,11,16,17,19,20,21,23 \
    --prefix decamp2026d1 --outdir /tmp/aoshu/crops --images-dir ~/kidreminder/math-images

# 3) 出图后一定人工看一遍再录：把 crops/*.png 拼成 contact sheet 读一遍，
#    核三件事 —— 题号对不对、题面里有没有混进老师的红字、答案图里最终答案有没有被切掉。
#    （Q23 的「=2602」正好压在下一题题号那一行上，靠 --ans-tail 才没切掉。）

# 4) 抄题干和答案进 JSON（照老师板书写，看不准的标 needsReview: true，不要自己算完改数），
#    先 dry-run 再导入
ADMIN_PIN=1056 node ~/kidreminder/tools/math-olympiad/import_json.mjs \
    ~/kidreminder/tools/math-olympiad/import-decamp2026d1.json --dry-run
ADMIN_PIN=1056 node ~/kidreminder/tools/math-olympiad/import_json.mjs \
    ~/kidreminder/tools/math-olympiad/import-decamp2026d1.json
```

导入按 `sourceRef` 幂等：重跑同一份 JSON 只更新内容字段，孩子已经攒下的 `correct_count`
不动；文字答案或答案图这次留空的，沿用库里旧的（`COALESCE(NULLIF(?,''), …)`）。

## 裁图的两个坑

1. **题块边界按整行空白切，不按颜色切。** 早先用「左边绿色题号圆点」定位，三题一页的
   页面上会漏掉一个（题号被图形压住就检测不到），改成 ≥40pt 的整行空白分段之后 11 页
   25 道题全部对上；绿色圆点只留着交叉核对块数（`⚠ 题块数和题号数不一致` 就是要人看一眼）。
2. **两份 PDF 的坐标能直接共用**（同一套排版，逐页题号位置差 &lt;1pt），所以答案图用题面的
   同一块 y 范围，只是 x 从整页宽取（老师的字会写到左边距外）。题面图切到下一题题号为止
   （干净），答案图多带 `--ans-tail`（默认 44pt）—— 老师常把最终答案压到下一题题号那一行上。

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
