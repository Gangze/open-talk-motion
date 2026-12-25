# Open Talk Motion · 口播动效工作台

一款可以离线使用的中文口播拍摄和剪辑工具。粘贴一段口播，逐句安排手势、录屏、动效和提示音，再把透明图层叠到自己的视频上。

**[下载网页版 · 2.2 MB](https://github.com/Gangze/open-talk-motion/releases/download/v1.0.0/open-talk-motion-web-v1.0.0.zip)**　｜　**[下载完整 Skill · 109 MB](https://github.com/Gangze/open-talk-motion/releases/download/v1.0.0/open-talk-motion-v1.0.0.zip)**　｜　[新手上手指南](QUICKSTART.md)　｜　[所有版本](https://github.com/Gangze/open-talk-motion/releases)

第一次用建议先试网页版。完整解压后，双击 `index.html`。打开「贴稿排镜头」，点「试填示例」，就能看见每句话怎么拍。

**“我说到第三步，第一步还留在画面上，这个怎么做的？”**

把流程写成三个短动词。拍的时候给卡片留出一侧，手掌停半拍。剪的时候每说一个动词，点亮一行。前两行留在原位，直到切进录屏。这个做法就是镜头 [05B](references/patterns.md#05B)。

![三步留屏示例，流程逐行点亮，前面的步骤仍然保留](examples/poster.jpg)

[下载 32 秒示范片](https://raw.githubusercontent.com/Gangze/open-talk-motion/main/examples/demo.mp4)　·　[原片六段拆解](references/making-of.md)　·　[照着拍一条 26 秒教程](references/shooting.md)　·　[68 镜手册](references/patterns.md)

## 第一次用，先打开网页

下载压缩包，**完整解压**，双击 [index.html](index.html)，用桌面 Chrome 或 Edge 打开。保留文件夹结构。在代码托管网站上直接点 HTML 通常只会看到源码。

1. **没有稿子**　先看 [26 秒拍摄表](references/shooting.md)，准备一条完整口播和一段录屏。
2. **已有稿子**　打开 [贴稿排镜头](assets/plan.html)，粘贴口播稿，或者点“试填示例”。逐句选镜头，下载 Markdown 拍摄表。它用本地文字规则给初稿，录完还要按真实动作微调。
3. **已经拍好**　选 [动效编辑器](assets/editor.html#flow)，点“选底片试摆”，改文案、位置和时长。点“保存参数”，下次可以继续改。点“导出透明 MOV”，放在口播上方一轨。播放器显示黑底时，先在剪辑软件里叠到画面上检查透明度。若不支持 PNG 编码的 MOV，改用每秒 30 帧的 PNG 序列。
4. **给一个动作配音**　在首页试听 WAV，拖到时间线上对齐动作。比如让卡片在第 6 秒落稳，图层从入场到落稳要 0.4 秒，就从第 5.6 秒放图层，把声音对准第 6 秒附近。

网页工具无需登录和联网。底片仅用于本机试摆，导出的图层不含底片和声音。提供 16∶9、9∶16、3∶4 三种画幅。试片以手机整理照片为例，数字用于说明动效，不代表实测成绩。

## 作为 Codex Skill 使用

把包含 SKILL.md 的整个 open-talk-motion 文件夹复制到个人技能目录。macOS 或 Linux 可在解压后的 open-talk-motion 目录中运行以下命令。若目标已存在会停止复制，请先保留旧版本。Windows 可直接复制到用户目录下的 .codex/skills/open-talk-motion。

    mkdir -p "$HOME/.codex/skills"
    test ! -e "$HOME/.codex/skills/open-talk-motion" && cp -R . "$HOME/.codex/skills/open-talk-motion"

重新打开 Codex 会话，输入自己想拍的主题。例如可以直接发这段话。

> $open-talk-motion 我要拍一条 45 秒的竖屏教程，教大家把手机照片分组。先给我可照念的口播，再逐句告诉我手放哪、要录什么屏、哪一拍出动效、什么时候撤。用得上再加提示音。帮我把拍摄表存成 Markdown。

有素材后，把粗剪、录屏和所需素材放进同一个新目录，再给出实际路径。

> $open-talk-motion 用我放在项目目录里的粗剪和录屏，保留原声。先检查画面和说话节奏，做一条 12 秒的样片。帮我留下改过的参数、透明图层和合成清单，别覆盖我的原视频。

## 八款现成图层

| 样片位置 | 镜号与做法 | 在哪句话上用 | 可改字 | 透明 MOV |
|---|---|---|---|---|
| 00–04 秒 | 05B 三步留屏 | 先分组，再挑选，最后导出 | [flow](assets/editor.html#flow) | [取用](assets/layers/flow.mov) |
| 04–08 秒 | 01C 漫画叫停 | 等一下，先检查原图 | [badge](assets/editor.html#badge) | [取用](assets/layers/badge.mov) |
| 08–12 秒 | 03H 方格扣减 | 用掉这么多，还剩多少 | [budget](assets/editor.html#budget) | [取用](assets/layers/budget.mov) |
| 12–16 秒 | 02F 两条对比 | 同一组照片，两种方法各花多久 | [compare](assets/editor.html#compare) | [取用](assets/layers/compare.mov) |
| 16–20 秒 | 06E 双掌数字牌 | 左边是原图，右边是保留的 | [hands](assets/editor.html#hands) | [取用](assets/layers/hands.mov) |
| 20–24 秒 | 04B 局部聚焦 | 看这里，选好导出位置 | [spot](assets/editor.html#spot) | [取用](assets/layers/spot.mov) |
| 24–28 秒 | 05L 口令键帽 | 记住这四个字，先选再存 | [keys](assets/editor.html#keys) | [取用](assets/layers/keys.mov) |
| 28–32 秒 | 06N 分句打字 | 今天先试着整理一个相册 | [type](assets/editor.html#type) | [取用](assets/layers/type.mov) |

每个预制 MOV 长 4 秒，1920 × 1080，30 fps，带透明通道和示例文字。换内容请先改字。原片 6 段共 68 镜、368 个动作节点。上表 8 款把其中可复用的部分重新画成模板。其余 60 镜提供拍法和逐步拆解。抠人、手掌移动跟踪、录屏裁切和逐字校时仍需按素材处理。

## 六个提示音

[轻弹](assets/sfx/S001.wav) 给卡片，[短扫](assets/sfx/S002.wav) 给转场，[点按](assets/sfx/S003.wav) 给真实点击，[笔触](assets/sfx/S004.wav) 给划线，[确认](assets/sfx/S005.wav) 给已完成的操作，[落点](assets/sfx/S006.wav) 给关键数字。

[原工程声音时间表](references/sound-cues.csv) 记录 1,733 个声音事件，包含叠层、重复调用和留白标记。表中有些类别只记录用法。包内可独立取用的 WAV 共 6 个。原片人声、第三方音效、音乐和原始工程未附带。

## 在本地重新合成

完整 Skill 包已含底片、8 个透明图层和声音。以下命令在包根目录执行。需要 Python 3.9+、带 libx264 和 AAC 编码器的 FFmpeg 及 ffprobe。网页工具没有这些依赖。

    python3 scripts/compose.py demo.json -o my-demo.mp4 --check
    python3 scripts/compose.py demo.json -o my-demo.mp4
    python3 tests/test_compose.py
    python3 tests/test_demo.py

[demo.json](demo.json) 中每层的 start、end 是相对主片开头的秒数。换成自己的视频，先在单独的素材目录写清单，把需要用的声音和图层复制进去。路径必须相对清单目录。默认不覆盖同名文件。详见 [输入格式和限制](references/composition.md)。

### 可选的批量渲染

用 Node.js 22、Playwright 和本机 Chrome 或 Chromium 跑同一套 Canvas 绘制代码。仅在需要命令行改字或重建示例舞台时安装。首次安装依赖可能需要网络。

    npm install --no-save --package-lock=false
    npx playwright install chromium
    node scripts/render.cjs --template flow --words "整理照片|先分组|再挑选|最后导出" --seconds 4 --format wide --out step.mov
    node scripts/render.cjs --settings examples/flow.json --format tall --out vertical.png
    node scripts/stage.cjs new-stage.mp4

已有 Chrome 可设置 CHROME_PATH 指向浏览器可执行文件，跳过下载 Chromium。可选画幅为 wide、tall、poster。文字按编辑器字段顺序填写，时长使用编辑器下拉框中的值。图层可导出 .mov、.png 或 .zip。示例舞台是用来说明动效的无声底片，字幕已经画在底片中。合成脚本不自动转写、跟踪或生成音乐。

## 从源码开始改

- [SKILL.md](SKILL.md) 规定如何从口播走到拍摄、选镜和验片。
- [assets/editor.html](assets/editor.html) 内的 snippets、defaults 和 motion 管理模板参数和逐帧绘制。编辑器采用浏览器原生 Canvas。
- [镜头数据](references/patterns.json) 存每个镜头的入场、退场、拍法、备用方案和 30 fps 相对帧。index.html 和 assets/plan.html 为离线打开内置了镜头数据，修改 JSON 或声音时间表后，运行 python3 scripts/sync_catalog.py 同步两个页面和镜头手册。加 --check 可检查数据是否一致。
- [scripts/compose.py](scripts/compose.py) 负责叠图、混合已有音效和编码。[tests/test_compose.py](tests/test_compose.py) 验证时间边界、旋转和输入保护。[tests/test_demo.py](tests/test_demo.py) 校验随包样片的 8 层透明视频和 10 个声音落点。

按 [MIT License](LICENSE) 提供。素材范围、外部工具和再发布注意事项见 [NOTICE.md](NOTICE.md)。
