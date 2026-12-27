[日本語はこちら](README.ja.md)

# ProceduralDrawingMaterialSamples

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=flat)](LICENSE)
![Repo Size](https://img.shields.io/github/repo-size/EmbarrassingMoment/ProceduralDrawingMaterialSamples?style=flat)
[![Sponsor](https://img.shields.io/badge/Sponsor-EmbarrassingMoment-ff69b4?style=flat&logo=github-sponsors&logoColor=white)](https://github.com/sponsors/EmbarrassingMoment)

## About this Repository

This repository is a collection of Materials and Material Functions created in Unreal Engine 5 (UE5) that draw shapes without using textures.
This project is dedicated to supporting individual developers in the Unreal Engine community.
You are free to use it as long as it does not violate the terms of the [LICENSE](LICENSE) file.

## Features

* **No Textures for Shapes:** Every shape and pattern is calculated inside the material. Textures appear only as sample input (the debug images that transitions switch between, a star image for the outline effect) or as small lookup tables (the 7- and 14-segment displays, the heights of the hills in `M_SynthwaveXmas`).
* **Customizable:** Easily adjust colors, shapes, and animations by changing parameters. Many materials come with Material Instances that show variations.
* **Three Ways to Use Them:** Surface materials go on meshes, User Interface materials go into UMG widgets, and Post Process materials apply to the whole screen.
* **Variety of Samples:**
    * Shapes and icons: circles, polygons, stars, hearts, gears, hazard marks, yin-yang
    * Seasonal motifs: cherry blossoms, maple and ginkgo leaves, snowflakes, falling snow
    * Animation: radar, ECG, waves, tunnels, sci-fi rings, warp effects
    * Transitions and dissolves: hex, triangle and rectangle tiles, burn, page curl, ripple, vortex, sliding shoji screens
    * Post process: VHS, old TV, glitch, night vision, halftone, ink painting (sumi-e), speed lines, damage vignette, binocular view
    * UI: loading icons, gauges, radar chart, 7- and 14-segment displays, potion and liquid, a mitsudomoe crest, an animated synthwave Christmas screen

## Showcase

| Radar | Animation |
| :---: | :---: |
| ![Radar](gif/Rader.gif) | ![Animation](gif/Animation.gif) |
| **SnowFlake** | **Transition** |
| ![SnowFlake](gif/Snow.gif) | ![Transition](gif/Transition.gif) |
| **OldTV** | **Others** |
| ![OldTV](gif/OldTV.gif) | ![Others](gif/Samples.gif) |
| **PageCurl** | |
| ![PageCurl](gif/PageCurl.gif) | |

## Showcase Levels

Open these levels from `Content/Levels` to see the materials side by side.

| Level | What it shows |
| --- | --- |
| `Showcase_Shape` | 27 shapes, SDF shapes, icons, and seasonal motifs |
| `Showcase_Seasons` | 7 seasonal motifs grouped into spring, autumn, and winter |
| `Showcase_Animation` | 20 animated materials: waves, radial effects, patterns, transitions, and a glitch |
| `Showcase_Transition` | 12 screen transitions: wipes and distortions |
| `Showcase_Dissolve` | 21 dissolves and fades on rectangle, triangle, dot, and hex grids |
| `Showcase_Hex` | 8 hexagon grid materials: tilings, a dissolve, and animations |
| `Showcase_PostProcess` | 29 post process effects, one per booth |
| `Showcase_UI_LoadingIcon` | 5 UI loading icons |
| `Showcase_UI_Status` | UI radar charts (4 materials and 2 instances) and a battery gauge |
| `Showcase_UI_Graphic` | UI illustrations (a lemon slice, a mitsudomoe crest, and a synthwave Christmas screen) and a warp background |
| `Showcase` | The original level, with about half of all the materials |

### Showcase_Shape

![Showcase_Shape](docs/images/Showcase_Shape.jpg)

### Showcase_Seasons

![Showcase_Seasons](docs/images/Showcase_Seasons.jpg)

### Showcase_Animation

Every material here loops over time, so the image below is a single moment.

![Showcase_Animation](docs/images/Showcase_Animation.jpg)

### Showcase_Transition

Each transition loops between two images, so the image below is a single moment. Wipes move a shaped edge (fire, a page curl, halftone dots) across the surface; distortions ripple, warp, or blur one image into the other. `M_FlipTransition`, next to `M_Flip_Transition`, is a rebuild of it with the same parameters and defaults and its bugs fixed: the tiles now turn over instead of being cut out by a band.

![Showcase_Transition](docs/images/Showcase_Transition.jpg)

### Showcase_Dissolve

All but `M_TriangleTiling` loop over time, so the image below is a single moment. Versions such as `M_Rect_Dissolve` to `M_Rect_Dissolve_V6` are shown side by side when they look different. `M_TriangleTiling` draws a still triangle grid whose 1 px lines read as dots from the default camera; move closer to see the grid.

![Showcase_Dissolve](docs/images/Showcase_Dissolve.jpg)

### Showcase_Hex

All but `M_HexTiling` loop over time, so the image below is a single moment. Like `M_TriangleTiling`, `M_HexTiling` is a still grid with thin lines that read as dots from the default camera.

![Showcase_Hex](docs/images/Showcase_Hex.jpg)

### Showcase_PostProcess

Each booth has its own bounded Post Process Volume, so an effect applies only while the camera is inside that booth. The level opens in front of the first booth: move along the +X axis, or pilot one of the `Cam_<material name>` cameras in the Outliner. Below are 12 of the 29 booths.

`M_ShojiSlide` closes two sliding paper screens (shoji) from the sides. It loops by default; turn off `PreviewLoop` to drive it with `Progress`, and set `Lattice` and `Translucency` to 0 for plain fusuma panels. `M_BinocularView` draws the two eyepieces and a rangefinder reticle over the scene.

![Showcase_PostProcess](docs/images/Showcase_PostProcess.jpg)

### Showcase_UI_LoadingIcon

The icons are placed in a widget (`Content/Widgets/WBP_Showcase_UI_LoadingIcon`) that is added to the screen at runtime. Press Play (PIE) to see them.

![Showcase_UI_LoadingIcon](docs/images/Showcase_UI_LoadingIcon.png)

### Showcase_UI_Status

The radar chart is made of two layers: `M_Rader_Chart_BG` draws the scale and `M_Rader_Chart_Core` draws the values. `M_Rader_Chart` combines them, and `MI_Rader_Chart` sets different values. As with the loading icons, press Play (PIE) to see the widget (`Content/Widgets/WBP_Showcase_UI_Status`).

The second row, `Materials/Ui/RadarChart/M_RadarChart`, is a redesign of it in thin lines. It draws the scale and the values in one material, and takes the six axis values as `Value1` to `Value6` (0 to 1: 0 is the centre, 1 the outline). Lines and fill edges are antialiased, the fill is translucent and the background is transparent. It uses no Custom node, only standard nodes and the five material functions in the same folder. `MI_RadarChart` sets different values. To animate a change, interpolate the values in your widget and pass them every frame; the material only draws the values it is given.

![Showcase_UI_Status](docs/images/Showcase_UI_Status.png)

### Showcase_UI_Graphic

Press Play (PIE) to see the widget (`Content/Widgets/WBP_Showcase_UI_Graphic`).

`M_Mitsudomoe` is the Japanese crest of three comma shapes, drawn from a signed distance function. `NSym` sets the number of commas, and static switches add a ring, mirror it, invert it, or make the outside transparent.

`M_SynthwaveXmas` is a synthwave "Merry Christmas" screen that loops every 16 seconds: a turning wireframe tree with bulbs, neon-tube lettering, a night city, hills, snow, and a curved CRT picture. Use it on a full-screen UMG Image; it adapts to the aspect ratio, and 16:9 shows the whole title. The layers are Custom nodes (HLSL), and it is much heavier than the other UI materials, so it suits a title or greeting screen rather than a small icon.

![Showcase_UI_Graphic](docs/images/Showcase_UI_Graphic.png)

## Material Catalog

The project has 180 materials, 102 material functions, and 86 material instances. The [Material Catalog](docs/MaterialCatalog.md) lists all of them, with the domain of each material and the showcase level that displays it.

| Category | Examples | Materials |
| --- | --- | ---: |
| Shapes | circle, polygon, ring, rounded rectangle, star, heart, grid, yin-yang | 24 |
| Icons | star, cherry blossom, gear, hazard mark, radar, loading icons | 9 |
| Seasons | maple and ginkgo leaves, snowflakes, falling snow | 5 |
| Animation & Effects | ECG, waves, tunnels, spirals, hex patterns, sci-fi rings, warp, lens flare, caustics | 40 |
| Dissolve & Fade | rectangle, triangle and hex dissolves, dot and hex fades | 22 |
| Transitions | burn, flip, page curl, ripple, warp, zoom blur | 13 |
| Post Process | VHS, old TV, glitch, night vision, halftone, sumi-e, speed lines, damage vignette, binocular view, screen transitions | 42 |
| UI | loading icons, gauges, radar chart, 7- and 14-segment displays, potion, outline, mitsudomoe crest, synthwave Christmas screen | 24 |
| Work in Progress | unfinished materials | 1 |

## Reusable Material Functions

The Material Functions are building blocks that you can call from your own materials. Most of them are in `Content/Materials/Function`. Some useful ones:

| Function | What it does |
| --- | --- |
| `MF_DrawCircle` / `MF_DrawCircle_AA` | Circle (`_AA` adds an anti-aliased edge) |
| `MF_DrawPolygon` / `MF_DrawPolygon_AA` | Regular polygon with any number of sides |
| `MF_DrawRoundedRectangle` | Rectangle with rounded corners |
| `MF_DrawRing` | Ring |
| `MF_DrawStar` / `MF_DrawPentagram` | Stars |
| `MF_DrawHeart` | Heart |
| `MF_SDBox` / `MF_Capsule` | Box and capsule shapes from signed distance functions |
| `MF_DrawHexTiling` / `MF_DrawTriangleTiling` | Hexagon and triangle tiling patterns |
| `MF_HalftoneDot` | Halftone dot pattern |
| `MF_N21` | Pseudo-random value from a 2D input |
| `MF_GLSLMod` | GLSL-style `mod` (`x - y * floor(x / y)`), which differs from HLSL `fmod` for negative values |
| `MF_SmoothMin` / `MF_SmoothMax` | Smooth minimum and maximum, for blending distance fields |
| `MF_EaseOutExpo` / `MF_SmootherStep` | Easing curves for animation |
| `MF_PingPong` | Value that moves back and forth |
| `MF_Posterize` | Reduces a value to a fixed number of steps |

`Content/Materials/PostProcess/MaterialFunctions/VHS` holds 18 more functions for retro screen effects, such as CRT curvature, chromatic aberration, scanlines, vignette, and noise.

## Requirements

* Unreal Engine 5.9 or later to open this project
    * The assets are still saved with 5.8, so you can also copy the `Content` folder into a 5.8 project. They cannot be opened in earlier versions.

## How to Use

1.  Clone or download this repository.
2.  Copy the contents of the `Content` folder from this repository into your project's `Content` folder.

## License

This project is licensed under the [MIT License](LICENSE).

## Acknowledgements (in no particular order)

This project was made possible by referencing the following websites and resources. Thank you very much.

* [Drawing a circle with only a shader - Terachur Blog (Japanese)](https://karanokan.info/2019/03/31/post-2465/)
* [Rounded Rectangle Node - Unity Documentation](https://docs.unity3d.com/Packages/com.unity.shadergraph@6.9/manual/Rounded-Rectangle-Node.html)
* [Introduction to Drawing with Unity Shaders - Scrapbox (Japanese)](https://scrapbox.io/Porin-Room/Unity%E3%82%B7%E3%82%A7%E3%83%BC%E3%83%80%E3%83%BC%E3%81%8A%E7%B5%B5%E6%8F%8F%E3%81%8D%E5%85%A5%E9%96%80)
* [shadertoy](https://www.shadertoy.com/)
    * [MlySzw](https://www.shadertoy.com/view/MlySzw)
    * [MlBBWt](https://www.shadertoy.com/view/MlBBWt)
    * [WdVfzt](https://www.shadertoy.com/view/WdVfzt)
    * [4tGfWy](https://shadertoy.com/view/4tGfWy)
* [Eiliram's ArtStation](https://eiliram.artstation.com/projects/KaDLKR)
* [【ShaderGraph】Triangle effect that splits into a grid and expands from the center - Zenn (Japanese)](https://zenn.dev/r_ngtm/books/shadergraph-cookbook/viewer/recipe-triangle-effect)
* [Creating shapes with only UE4 materials - Qiita (Japanese)](https://qiita.com/edo_m18/items/37d8773a5295bc6aba3d)
* [cmzw_ on Twitter](https://twitter.com/cmzw_)
* [【UE5】Creating an arrow with materials - Renard's Blog (Japanese)](https://renard-blog.netlify.app/2023/05/25/_25/)
* [2D Distance Functions - Iñigo Quilez](https://iquilezles.org/articles/distfunctions2d/)

### Textures Used

* [Debug Textures for VFX - Real Time VFX](https://realtimevfx.com/t/debug-textures-for-vfx/7510)
