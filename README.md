<p align="center">
  <a href="docs/film.webp">
    <picture>
      <source media="(max-width: 620px)" srcset="docs/frames/sentinel.jpg">
      <img src="docs/frames/vigil.jpg" width="100%" alt="哥特王座厅内，银发龙娘坐在烛光中，巨龙在身后低首守望">
    </picture>
  </a>
</p>
<h1 align="center">守夜 · 神徽</h1>
<p align="center"><strong>循着烛光，走近巨龙守候的王座。</strong><br><em>日式半写实 × 哥特幻想 · Night Vigil</em></p>
<p align="center">
  <strong><a href="https://github.com/MrNine-Jiu/night-vigil/releases/download/v1.0.0/Night-Vigil-4K.mp4">下载 4K</a></strong> · <a href="https://github.com/MrNine-Jiu/night-vigil/releases/download/v1.0.0/Night-Vigil-1080p.mp4">下载 1080p</a> · <a href="https://github.com/MrNine-Jiu/night-vigil/releases/download/v1.0.0/Night-Vigil.blend">下载工程</a><br>
  15 秒 · 5 个镜头 · 24 fps · 全片无声
</p>
<p align="center">
  <img src="docs/media/tools.svg" alt="Blender 5.3.1 · Cycles 4K · Tripo Smart Mesh">
  <img src="docs/media/formats.svg" alt="Python 3.12 · FFmpeg H.264 · OpenCV 5.1.0">
</p>
<p align="center"><a href="#film">短片</a> · <a href="#shots">分镜</a> · <a href="docs/production.md">制作手记</a> · <a href="#project">下载</a> · <a href="#restore">还原工程</a></p>

---

<a id="film"></a>

一束冷光越过高窗，落在王座旁的银发上。巨龙俯下头。她合上眼睛，再抬眼时，发间的金结亮了一瞬。

<details>
<summary><strong>展开 15 秒动态预览</strong>　·　832 × 468　·　12 fps</summary>
<p align="center">
  <img src="docs/film.webp" width="100%" alt="从入殿到归寂的五镜动态预览">
</p>
</details>

<a id="shots"></a>

## 五个镜头

<p align="center">
  <a href="docs/frames/threshold.jpg"><img src="docs/frames/threshold.jpg" width="49%" alt="石柱后方，殿内深处的烛光与王座"></a>
  <a href="docs/frames/light.jpg"><img src="docs/frames/light.jpg" width="49%" alt="龙娘抬眸，金色神徽与紫晶映着窗光"></a>
</p>

[入殿](docs/frames/threshold.jpg) · [闻声](docs/frames/listening.jpg) · [守望](docs/frames/sentinel.jpg) · [合眸](docs/frames/stillness.jpg) / [仰光](docs/frames/light.jpg) · [归寂](docs/frames/vigil.jpg)

[**制作手记**](docs/production.md) · [结构图](docs/design/plan.jpg) · [镜头表](docs/shots.txt) · [后期脚本](post/finish.py)

<a id="project"></a>

## 成片和工程

想查看灯光、动作和运镜，直接打开 [五镜主工程](https://github.com/MrNine-Jiu/night-vigil/releases/download/v1.0.0/Night-Vigil.blend) 即可。Blender 5.3.1 工程包含 46 张内嵌图像、两套绑定与 80,798 条毛发曲线。时间轴从 1 到 360 帧，默认停在第 116 帧。按 Shift + ← 回到开头，按空格播放。

| 下载 | 内容 | 大小 |
| --- | --- | ---: |
| [4K](https://github.com/MrNine-Jiu/night-vigil/releases/download/v1.0.0/Night-Vigil-4K.mp4) / [1080p](https://github.com/MrNine-Jiu/night-vigil/releases/download/v1.0.0/Night-Vigil-1080p.mp4) | H.264，Rec.709，全片无声 | 111 / 44 MiB |
| [六张 4K 剧照](https://github.com/MrNine-Jiu/night-vigil/releases/download/v1.0.0/Night-Vigil-Stills-4K.zip) | 原始 PNG，含合眸与抬眼两个瞬间 | 208 MiB |
| [五镜主工程](https://github.com/MrNine-Jiu/night-vigil/releases/download/v1.0.0/Night-Vigil.blend) | 角色、巨龙、王座厅、镜头、灯光与动画 | 418 MiB |
| [王座厅与后期](https://github.com/MrNine-Jiu/night-vigil/releases/download/v1.0.0/Night-Vigil-Scene.zip) | 场景白模、结构图册、建筑部件、本地审片页与调色代码 | 144 MiB |
| [龙娘](https://github.com/MrNine-Jiu/night-vigil/releases/download/v1.0.0/Night-Vigil-Heroine.zip) | 人物设定、独立站姿、神徽发饰、FBX 和贴图 | 285 MiB |
| [银发 Groom](https://github.com/MrNine-Jiu/night-vigil/releases/download/v1.0.0/Night-Vigil-Groom.zip) | 坐姿动画、纯曲线、导模与发流 | 354 MiB |
| [守夜巨龙](https://github.com/MrNine-Jiu/night-vigil/releases/download/v1.0.0/Night-Vigil-Dragon.zip) | 造型、136 骨绑定、16 秒独立循环和分件设计 | 262 MiB |
| [巨龙重绘](https://github.com/MrNine-Jiu/night-vigil/releases/download/v1.0.0/Night-Vigil-UDIM.zip) | 重绘工程、UV 线框、分区遮罩及 1001–1008 贴图 | 345 MiB |

[轻量预览 MP4](docs/Night-Vigil-720p.mp4)　·　[全部下载](https://github.com/MrNine-Jiu/night-vigil/releases/tag/v1.0.0)　·　[SHA-256 校验表](SHA256SUMS.txt)

<a id="restore"></a>

## 还原完整项目

公开版包含两种分辨率的完整无声正片。ProRes 剪辑母版仅作本地存档。

在仓库根目录用 Python 3.9 或更高版本运行以下命令。脚本只使用标准库，按[文件清单](manifest.json)下载正式发行附件并校验每个文件。完整项目共 179 个文件，约 2.15 GiB。

```shell
python restore.py
```

完成后打开 `Night-Vigil/README.md`。如果只需要部分内容，可以挑选分组。

```shell
python restore.py --only main
python restore.py --only scene hd stills
python restore.py --only dragon udim
```

第二条命令会备齐本地审片页、1080p 全片、剧照和发饰细节，页面在 `Night-Vigil/石龙圣龛/E_神徽试映/预览/`。4K 全片可另行下载。

用 `python restore.py --list` 查看所有分组。已手动下载附件时，将它们放在 `downloads` 目录，用 `python restore.py --local downloads` 离线组装。运行 `python restore.py --verify` 可复核完整目录。脚本会跳过校验通过的文件，遇到已有内容与清单不符时会停止，保留手动改动。
