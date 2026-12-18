# Review video panjang L001_map_projections

Judul: **Every map you've seen is lying to you: map projections explained with real data**  
MP4: `D:\ShortsFactory\renders\draft\L001_map_projections.mp4`  
Thumbnail: `D:\ShortsFactory\renders\draft\L001_map_projections_thumb.jpg`  
Durasi 8.32 menit (499.0 dtk) · -14.2 LUFS · true peak -2.3 dB · WER 1.5% · kemiripan teks 0.244 (0004_alaska)

**QC: 37/37 lolos, 0 GAGAL, 0 PERINGATAN.** Diupload PUBLIC: https://youtu.be/ucOvM4MScjk (thumbnail kustom: gagal: HTTP 403 The authenticated user doesn't have permissions to upload and set custom video thumbnails.)

## Chapter (otomatis di deskripsi)

- 00:00 Intro (22 dtk)
- 00:21 What is a map projection? (44 dtk)
- 01:05 Mercator: built for sailors (60 dtk)
- 02:04 How big is the distortion? (102 dtk)
- 03:47 Better ways to flatten the world (96 dtk)
- 05:23 The real sizes (60 dtk)
- 06:23 The comparison nobody expects (73 dtk)
- 07:36 Which map to trust? (43 dtk)

## Waktu build & beban

| Tahap | Waktu (dtk) | CPU rata-rata | CPU maks | RAM sistem maks | RSS Python maks |
|---|---|---|---|---|---|
| facts | 0.24 | -% | -% | - GB | - GB |
| tts | 312.26 | 54.9% | 91.8% | 8.81 GB | 0.83 GB |
| whisper | 180.22 | 61.5% | 97.7% | 9.11 GB | 1.16 GB |
| visuals | 229.71 | 17.0% | 62.3% | 9.63 GB | 1.95 GB |
| encode | 121.89 | 68.9% | 88.3% | 9.91 GB | 1.1 GB |
| qc | 32.02 | 79.8% | 97.5% | 8.93 GB | 1.1 GB |
| total | 877.76 | -% | -% | - GB | - GB |

CPU logis: 8, RAM total: 15.7 GB. CPU = beban seluruh sistem (termasuk FFmpeg/ONNX). Frame unik: 564

## Naskah lengkap


### 00:00 Intro

1. Pull up almost any web map, and Greenland looks about as big as Africa.
2. On a Mercator map, Greenland covers about 106 percent of Africa's area.
3. In reality, it's about 7 percent. Every flat map gets something wrong.
4. Today we'll measure exactly how wrong, with real map data, and find a comparison that surprises almost everyone.

### 00:21 What is a map projection?

5. First, what is a map projection?
6. The Earth is round, but screens and paper are flat. A projection is the math that flattens the globe.
7. You can't flatten a sphere without stretching or tearing it. Try it with an orange peel.
8. Here is the same world on Mercator,
9. on Robinson,
10. on Winkel Tripel,
11. and on Equal Earth. Same data, very different pictures.
12. Mapmakers have designed many projections, each for a different purpose.
13. Every projection makes a trade-off. It can keep areas true, or keep local shapes and angles true.
14. But not both at once. Which one a map keeps decides what it gets wrong.
15. Maps that keep local shapes and angles are called conformal. Maps that keep areas are called equal-area.

### 01:05 Mercator: built for sailors

16. Let's start with the most famous one.
17. Gerardus Mercator presented his projection in 1569.
18. He made it for navigation at sea, centuries before anyone imagined a web map.
19. Its big advantage: a straight line on the map is a line of constant compass direction.
20. For sailors, that was perfect. Set a bearing, and follow the line.
21. It also keeps local shapes looking right.
22. That's one reason many web maps use a version of it, called Web Mercator.
23. When you zoom into a city, streets meet at the right angles, and north stays up everywhere on the map.
24. But there's a catch. On a globe, the lines of longitude meet at the poles.
25. Mercator draws them as straight, parallel lines instead.
26. So near the poles, the map has to stretch everything from east to west.
27. To keep shapes right, it stretches north to south by the same amount.
28. Look at these circles. On the globe, every one of them is the same size.
29. Near the equator they stay small. Toward the poles, they balloon.

### 02:04 How big is the distortion?

30. So how big is the distortion? Let's measure it.
31. Take a small patch of land at the equator, and the same patch further north.
32. At 30 degrees, Mercator shows it about 1.3 times bigger than it really is.
33. At 45 degrees, about 2.0 times. At 60 degrees, about 4.0 times.
34. At 70 degrees, roughly 8.4 times. And at 80 degrees, about 32.8 times.
35. Notice that it doesn't grow evenly. It explodes as you get close to the poles.
36. At 60 degrees, every distance is stretched both east to west and north to south, so the area grows about 4.0 times.
37. The poles can't be shown at all. They would sit infinitely far away, so Mercator maps are cut off.
38. It's also why the scale bar on a web map changes as you scroll north.
39. Now let's do this for real countries, using Natural Earth map data.
40. I measured each country's area on a Mercator map, and again on an equal-area map.
41. Divide one by the other, and you get how much Mercator inflates it.
42. Near the equator, almost nothing changes. Brazil, Indonesia, India and the DR Congo stay close to their real size.
43. Move north and it grows. The United States is inflated about 2.3 times, the United Kingdom about 2.9 times.
44. Russia comes out about 4.9 times too big, Canada about 5.1, and Norway about 8.9.
45. And Greenland? About 16.3 times bigger than reality, the most of any country on this list.
46. That's why Greenland rivals Africa on a Mercator map.
47. Africa sits across the equator, so it's inflated only about 1.1 times.

### 03:47 Better ways to flatten the world

48. So if Mercator distorts size this much, what are the alternatives?
49. Equal-area projections keep every region's size in the right proportion.
50. Karl Mollweide published one in 1805. Its oval keeps areas true, but squeezes shapes near the edges.
51. A newer one, called Equal Earth, was invented in 2018 by a team of cartographers.
52. On both, Greenland covers about 7 percent of Africa's area, matching reality.
53. Look at the circles again. On Equal Earth they all cover the same area, even though they get squashed near the poles.
54. Then there are compromise projections.
55. They don't keep areas or shapes exactly true. Instead, they try to keep every kind of error small.
56. Arthur Robinson devised his projection in 1963. National Geographic began using it for world maps in 1988.
57. In 1998, National Geographic replaced it with the Winkel Tripel, proposed by Oswald Winkel in 1921.
58. Both draw the poles as lines, not points, which is why Antarctica looks stretched along the bottom.
59. So how big does Greenland look on each of them, compared with Africa?
60. On Mercator, about 106 percent. On Winkel Tripel, about 18. On Robinson, about 14.
61. And on both equal-area maps, about 7 percent, matching the true value.
62. Compromise maps still inflate Greenland, but far less than Mercator.
63. And no projection is wrong for every job. Mercator still works well for navigation and zoomed-in street maps.

### 05:23 The real sizes

64. Now let's put the real sizes side by side.
65. Greenland is about 2.17 million square kilometers. Africa is about 29.9 million.
66. Africa could hold Greenland about 14 times over.
67. Russia is the largest country on Earth, at about 17.0 million square kilometers.
68. On Mercator, Russia looks about 2.5 times the size of Africa.
69. In reality, Africa is about 1.8 times bigger than Russia.
70. On Mercator, Canada looks about 1.5 times as big as Africa.
71. In reality, Africa is about 3 times bigger than Canada.
72. On Mercator, Canada also looks about 2.3 times the size of the United States.
73. In reality, Canada is only about 5 percent bigger.
74. And Antarctica? On many world maps it's a thin strip along the bottom, or it's cut off completely.
75. In our map data, Antarctica covers about 12.4 million square kilometers, more than Canada at 9.9 million.

### 06:23 The comparison nobody expects

76. Now here's the comparison that surprises almost everyone.
77. Look at Greenland and the Democratic Republic of the Congo on a Mercator map.
78. Greenland looks about 15 times bigger.
79. But measure them properly, and the DR Congo is actually about 7 percent bigger than Greenland.
80. DR Congo covers about 2.32 million square kilometers. Greenland, about 2.17 million.
81. Now try Brazil. On Mercator, Greenland looks about 3.9 times bigger than Brazil.
82. In reality, Brazil is about 3.9 times bigger than Greenland.
83. Now try Mexico. On Mercator, Greenland looks about 15 times bigger than Mexico.
84. In reality, Greenland is only about 11 percent bigger, at 2.17 million versus 1.96 million.
85. Same with Indonesia. On Mercator, Greenland looks about 19 times its size.
86. In reality, Greenland is only about 16 percent bigger than Indonesia.
87. And Australia? Greenland looks about 3.7 times bigger on Mercator.
88. In reality, Australia is about 3.5 times bigger than Greenland.
89. So on a Mercator map, size tells you more about latitude than about land.

### 07:36 Which map to trust?

90. So, which map can you trust?
91. Every flat map is a trade-off. Mercator keeps directions and local shapes, but inflates size far from the equator.
92. Greenland, inflated about 16.3 times. Russia, about 4.9. Countries near the equator, barely at all.
93. Equal-area maps keep sizes honest but bend shapes. Compromise maps spread the errors around.
94. So when you compare countries by size, reach for an equal-area map.
95. And next time you look at a world map, check Greenland first. Its size tells you a lot about the projection.
96. Which comparison surprised you the most? Tell me in the comments.
97. And for the quick version of the Greenland story, watch my Short on it next.

Jumlah kata: 1260

## Fakta (nilai tampil ← mentah · sumber · cara hitung)

- `gl_mkm2` = **2.17** ← 2171413.393858209 · natural_earth · luas sebenarnya: poligon NE 1:50m ({'name': 'Greenland'}) di EPSG:6933
- `gl_infl` = **16.3** ← 16.300784139902735 · natural_earth · luas tampak Web Mercator (EPSG:3857) / luas sebenarnya (EPSG:6933)
- `af_mkm2` = **29.9** ← 29890039.87535728 · natural_earth · luas sebenarnya: poligon NE 1:50m ({'continent': 'Africa'}) di EPSG:6933
- `af_infl` = **1.1** ← 1.1214023194241154 · natural_earth · luas tampak Web Mercator (EPSG:3857) / luas sebenarnya (EPSG:6933)
- `ru_mkm2` = **17.0** ← 16973513.36065018 · natural_earth · luas sebenarnya: poligon NE 1:50m ({'name': 'Russia'}) di EPSG:6933
- `ru_infl` = **4.9** ← 4.886768445668101 · natural_earth · luas tampak Web Mercator (EPSG:3857) / luas sebenarnya (EPSG:6933)
- `ca_mkm2` = **9.9** ← 9923083.185202902 · natural_earth · luas sebenarnya: poligon NE 1:50m ({'name': 'Canada'}) di EPSG:6933
- `ca_infl` = **5.1** ← 5.129715037143127 · natural_earth · luas tampak Web Mercator (EPSG:3857) / luas sebenarnya (EPSG:6933)
- `nw_mkm2` = **0.4** ← 386811.50056275417 · natural_earth · luas sebenarnya: poligon NE 1:50m ({'name': 'Norway'}) di EPSG:6933
- `nw_infl` = **8.9** ← 8.926457337352982 · natural_earth · luas tampak Web Mercator (EPSG:3857) / luas sebenarnya (EPSG:6933)
- `uk_mkm2` = **0.2** ← 240641.72692433643 · natural_earth · luas sebenarnya: poligon NE 1:50m ({'name': 'United Kingdom'}) di EPSG:6933
- `uk_infl` = **2.9** ← 2.9197977554700714 · natural_earth · luas tampak Web Mercator (EPSG:3857) / luas sebenarnya (EPSG:6933)
- `us_mkm2` = **9.5** ← 9455759.56894368 · natural_earth · luas sebenarnya: poligon NE 1:50m ({'name': 'United States of America'}) di EPSG:6933
- `us_infl` = **2.3** ← 2.294456731620323 · natural_earth · luas tampak Web Mercator (EPSG:3857) / luas sebenarnya (EPSG:6933)
- `br_mkm2` = **8.5** ← 8467098.25776304 · natural_earth · luas sebenarnya: poligon NE 1:50m ({'name': 'Brazil'}) di EPSG:6933
- `br_infl` = **1.1** ← 1.0644712440633333 · natural_earth · luas tampak Web Mercator (EPSG:3857) / luas sebenarnya (EPSG:6933)
- `id_mkm2` = **1.86** ← 1863909.1577187874 · natural_earth · luas sebenarnya: poligon NE 1:50m ({'name': 'Indonesia'}) di EPSG:6933
- `id_infl` = **1.0** ← 1.0115388748126624 · natural_earth · luas tampak Web Mercator (EPSG:3857) / luas sebenarnya (EPSG:6933)
- `cd_mkm2` = **2.32** ← 2324446.64160376 · natural_earth · luas sebenarnya: poligon NE 1:50m ({'name': 'Dem. Rep. Congo'}) di EPSG:6933
- `cd_infl` = **1.0** ← 1.015137277187189 · natural_earth · luas tampak Web Mercator (EPSG:3857) / luas sebenarnya (EPSG:6933)
- `au_mkm2` = **7.7** ← 7691236.6102142595 · natural_earth · luas sebenarnya: poligon NE 1:50m ({'name': 'Australia'}) di EPSG:6933
- `au_infl` = **1.3** ← 1.2556082377566882 · natural_earth · luas tampak Web Mercator (EPSG:3857) / luas sebenarnya (EPSG:6933)
- `in_mkm2` = **3.1** ← 3148262.594946932 · natural_earth · luas sebenarnya: poligon NE 1:50m ({'name': 'India'}) di EPSG:6933
- `in_infl` = **1.2** ← 1.196732254193029 · natural_earth · luas tampak Web Mercator (EPSG:3857) / luas sebenarnya (EPSG:6933)
- `mx_mkm2` = **1.96** ← 1957879.0358260132 · natural_earth · luas sebenarnya: poligon NE 1:50m ({'name': 'Mexico'}) di EPSG:6933
- `mx_infl` = **1.2** ← 1.2117802051737991 · natural_earth · luas tampak Web Mercator (EPSG:3857) / luas sebenarnya (EPSG:6933)
- `an_mkm2` = **12.4** ← 12356472.920005068 · natural_earth · luas poligon NE 1:50m ({'name': 'Antarctica'}) di Equal Earth EPSG:8857 (EPSG:6933 tidak mencakup kutub)
- `af_gl_merc` = **1** ← 0.9469715588876403 · natural_earth · luas tampak af / luas tampak gl di Web Mercator (EPSG:3857)
- `af_gl_true` = **14** ← 13.765246157134587 · natural_earth · luas sebenarnya af / gl di EPSG:6933
- `af_gl_more_pct` = **1277** ← 1276.5246157134588 · natural_earth · (luas sebenarnya af / gl - 1) x 100, EPSG:6933
- `ru_af_merc` = **2.5** ← 2.474603159374151 · natural_earth · luas tampak ru / luas tampak af di Web Mercator (EPSG:3857)
- `ru_af_true` = **0.6** ← 0.5678651962804481 · natural_earth · luas sebenarnya ru / af di EPSG:6933
- `ru_af_more_pct` = **-43** ← -43.21348037195519 · natural_earth · (luas sebenarnya ru / af - 1) x 100, EPSG:6933
- `af_ru_merc` = **0.4** ← 0.4041051981251446 · natural_earth · luas tampak af / luas tampak ru di Web Mercator (EPSG:3857)
- `af_ru_true` = **1.8** ← 1.7609813148438422 · natural_earth · luas sebenarnya af / ru di EPSG:6933
- `af_ru_more_pct` = **76** ← 76.09813148438423 · natural_earth · (luas sebenarnya af / ru - 1) x 100, EPSG:6933
- `ca_af_merc` = **1.5** ← 1.5186298348531413 · natural_earth · luas tampak ca / luas tampak af di Web Mercator (EPSG:3857)
- `ca_af_true` = **0.3** ← 0.33198628126903057 · natural_earth · luas sebenarnya ca / af di EPSG:6933
- `ca_af_more_pct` = **-67** ← -66.80137187309694 · natural_earth · (luas sebenarnya ca / af - 1) x 100, EPSG:6933
- `af_ca_merc` = **1** ← 0.6584883143012298 · natural_earth · luas tampak af / luas tampak ca di Web Mercator (EPSG:3857)
- `af_ca_true` = **3** ← 3.0121726601998757 · natural_earth · luas sebenarnya af / ca di EPSG:6933
- `af_ca_more_pct` = **201** ← 201.21726601998756 · natural_earth · (luas sebenarnya af / ca - 1) x 100, EPSG:6933
- `gl_cd_merc` = **15** ← 15.000531646747012 · natural_earth · luas tampak gl / luas tampak cd di Web Mercator (EPSG:3857)
- `gl_cd_true` = **1** ← 0.9341635789755254 · natural_earth · luas sebenarnya gl / cd di EPSG:6933
- `gl_cd_more_pct` = **-7** ← -6.583642102447462 · natural_earth · (luas sebenarnya gl / cd - 1) x 100, EPSG:6933
- `cd_gl_merc` = **0.07** ← 0.06666430387598017 · natural_earth · luas tampak cd / luas tampak gl di Web Mercator (EPSG:3857)
- `cd_gl_true` = **1.07** ← 1.0704763303838882 · natural_earth · luas sebenarnya cd / gl di EPSG:6933
- `cd_gl_more_pct` = **7** ← 7.047633038388823 · natural_earth · (luas sebenarnya cd / gl - 1) x 100, EPSG:6933
- `gl_id_merc` = **19** ← 18.773432637954432 · natural_earth · luas tampak gl / luas tampak id di Web Mercator (EPSG:3857)
- `gl_id_true` = **1** ← 1.164978123996006 · natural_earth · luas sebenarnya gl / id di EPSG:6933
- `gl_id_more_pct` = **16** ← 16.497812399600598 · natural_earth · (luas sebenarnya gl / id - 1) x 100, EPSG:6933
- `gl_au_merc` = **3.7** ← 3.6652253392812297 · natural_earth · luas tampak gl / luas tampak au di Web Mercator (EPSG:3857)
- `gl_au_true` = **0.3** ← 0.2823230520530974 · natural_earth · luas sebenarnya gl / au di EPSG:6933
- `gl_au_more_pct` = **-72** ← -71.76769479469026 · natural_earth · (luas sebenarnya gl / au - 1) x 100, EPSG:6933
- `au_gl_merc` = **0.3** ← 0.272834521054606 · natural_earth · luas tampak au / luas tampak gl di Web Mercator (EPSG:3857)
- `au_gl_true` = **3.5** ← 3.5420416176711167 · natural_earth · luas sebenarnya au / gl di EPSG:6933
- `au_gl_more_pct` = **254** ← 254.20416176711166 · natural_earth · (luas sebenarnya au / gl - 1) x 100, EPSG:6933
- `gl_mx_merc` = **15** ← 14.919054439829965 · natural_earth · luas tampak gl / luas tampak mx di Web Mercator (EPSG:3857)
- `gl_mx_true` = **1** ← 1.1090641220038944 · natural_earth · luas sebenarnya gl / mx di EPSG:6933
- `gl_mx_more_pct` = **11** ← 10.906412200389436 · natural_earth · (luas sebenarnya gl / mx - 1) x 100, EPSG:6933
- `gl_br_merc` = **3.9** ← 3.9271950828746283 · natural_earth · luas tampak gl / luas tampak br di Web Mercator (EPSG:3857)
- `gl_br_true` = **0.3** ← 0.2564530761016448 · natural_earth · luas sebenarnya gl / br di EPSG:6933
- `gl_br_more_pct` = **-74** ← -74.35469238983552 · natural_earth · (luas sebenarnya gl / br - 1) x 100, EPSG:6933
- `br_gl_merc` = **0.3** ← 0.2546346639006331 · natural_earth · luas tampak br / luas tampak gl di Web Mercator (EPSG:3857)
- `br_gl_true` = **3.9** ← 3.8993488212387497 · natural_earth · luas sebenarnya br / gl di EPSG:6933
- `br_gl_more_pct` = **290** ← 289.93488212387496 · natural_earth · (luas sebenarnya br / gl - 1) x 100, EPSG:6933
- `ca_us_merc` = **2.3** ← 2.3461921588146915 · natural_earth · luas tampak ca / luas tampak us di Web Mercator (EPSG:3857)
- `ca_us_true` = **1.0** ← 1.0494221128246632 · natural_earth · luas sebenarnya ca / us di EPSG:6933
- `ca_us_more_pct` = **5** ← 4.9422112824663245 · natural_earth · (luas sebenarnya ca / us - 1) x 100, EPSG:6933
- `lat30_x` = **1.3** ← 1.328885841148526 · proj_lib · sel 1x1 derajat berpusat di lintang 30: (luas EPSG:3857 / luas EPSG:6933) dibagi nilai di ekuator; dihitung dengan PROJ/pyproj
- `lat30` = **30** ← 30 · proj_lib · lintang (parameter)
- `lat45_x` = **2.0** ← 1.986685427842919 · proj_lib · sel 1x1 derajat berpusat di lintang 45: (luas EPSG:3857 / luas EPSG:6933) dibagi nilai di ekuator; dihitung dengan PROJ/pyproj
- `lat45` = **45** ← 45 · proj_lib · lintang (parameter)
- `lat60_x` = **4.0** ← 3.9602402141962023 · proj_lib · sel 1x1 derajat berpusat di lintang 60: (luas EPSG:3857 / luas EPSG:6933) dibagi nilai di ekuator; dihitung dengan PROJ/pyproj
- `lat60` = **60** ← 60 · proj_lib · lintang (parameter)
- `lat70_x` = **8.4** ← 8.449493645219437 · proj_lib · sel 1x1 derajat berpusat di lintang 70: (luas EPSG:3857 / luas EPSG:6933) dibagi nilai di ekuator; dihitung dengan PROJ/pyproj
- `lat70` = **70** ← 70 · proj_lib · lintang (parameter)
- `lat80_x` = **32.8** ← 32.76101692508452 · proj_lib · sel 1x1 derajat berpusat di lintang 80: (luas EPSG:3857 / luas EPSG:6933) dibagi nilai di ekuator; dihitung dengan PROJ/pyproj
- `lat80` = **80** ← 80 · proj_lib · lintang (parameter)
- `gl_af_pct_mercator` = **106** ← 105.59979237123547 · natural_earth · luas planar gl / luas planar af di proyeksi mercator (EPSG:3857)
- `gl_af_pct_robinson` = **14** ← 13.625799345488124 · natural_earth · luas planar gl / luas planar af di proyeksi robinson (+proj=robin +lon_0=0 +datum=WGS84 +units=m +no_defs)
- `gl_af_pct_winkel_tripel` = **18** ← 17.52736231721879 · natural_earth · luas planar gl / luas planar af di proyeksi winkel_tripel (+proj=wintri +lon_0=0 +datum=WGS84 +units=m +no_defs)
- `gl_af_pct_equal_earth` = **7** ← 7.264663363679786 · natural_earth · luas planar gl / luas planar af di proyeksi equal_earth (EPSG:8857)
- `gl_af_pct_mollweide` = **7** ← 7.1859643407300595 · natural_earth · luas planar gl / luas planar af di proyeksi mollweide (+proj=moll +lon_0=0 +datum=WGS84 +units=m +no_defs)
- `gl_af_pct_true` = **7** ← 7.264672121258766 · natural_earth · luas sebenarnya gl / af di EPSG:6933
- `mercator_year` = **1569** ← 1569 · wikipedia · <https://en.wikipedia.org/wiki/Mercator_projection> · dikutip dari https://en.wikipedia.org/wiki/Mercator_projection (diverifikasi 2026-12-15): "first presented by Flemish geographer and mapmaker Gerardus Mercator in 1569"
- `mollweide_year` = **1805** ← 1805 · wikipedia · <https://en.wikipedia.org/wiki/Mollweide_projection> · dikutip dari https://en.wikipedia.org/wiki/Mollweide_projection (diverifikasi 2026-12-15): "first published by mathematician and astronomer Karl (or Carl) Brandan Mollweide ... of Leipzig in 1805"
- `winkel_year` = **1921** ← 1921 · wikipedia · <https://en.wikipedia.org/wiki/Winkel_tripel_projection> · dikutip dari https://en.wikipedia.org/wiki/Winkel_tripel_projection (diverifikasi 2026-12-15): "proposed by German cartographer Oswald Winkel ... in 1921"
- `robinson_year` = **1963** ← 1963 · wikipedia · <https://en.wikipedia.org/wiki/Robinson_projection> · dikutip dari https://en.wikipedia.org/wiki/Robinson_projection (diverifikasi 2026-12-15): "The Robinson projection was devised by Arthur H. Robinson in 1963"
- `ngs_robinson_year` = **1988** ← 1988 · wikipedia · <https://en.wikipedia.org/wiki/Robinson_projection> · dikutip dari https://en.wikipedia.org/wiki/Robinson_projection (diverifikasi 2026-12-15): "began using the Robinson projection for general-purpose, full world maps in 1988"
- `ngs_winkel_year` = **1998** ← 1998 · wikipedia · <https://en.wikipedia.org/wiki/Winkel_tripel_projection> · dikutip dari https://en.wikipedia.org/wiki/Winkel_tripel_projection (diverifikasi 2026-12-15): "In 1998, the Winkel tripel projection replaced the Robinson projection as the standard projection for world maps made by the National Geographic Society"
- `equal_earth_year` = **2018** ← 2018 · wikipedia · <https://en.wikipedia.org/wiki/Equal_Earth_projection> · dikutip dari https://en.wikipedia.org/wiki/Equal_Earth_projection (diverifikasi 2026-12-15): "invented by Bojan Šavrič, Bernhard Jenny, and Tom Patterson in 2018"

## Hasil QC

| Grup | Cek | Hasil | Nilai | Syarat |
|---|---|---|---|---|
| teknis | resolusi 1920x1080 | OK | 1920x1080 | 1920x1080 |
| teknis | 30 fps | OK | 30/1 | 30/1 |
| teknis | codec h264 | OK | h264 | h264 |
| teknis | audio AAC 48 kHz | OK | aac 48000 | aac 48000 |
| teknis | durasi 480-720 dtk | OK | 499.0 | 480-720 |
| teknis | tanpa frame hitam | OK | 0 | 0 segmen |
| teknis | tanpa gambar beku >= 8 dtk | OK | 0 | < 8 dtk |
| teknis | tanpa jeda hening > 1.5 dtk | OK | 0 | <= 1.5 |
| teknis | tanpa clipping | OK | -2.4 | < -0.1 dBFS |
| teknis | loudness -14 ±0,5 LUFS | OK | -14.2 | -14.5..-13.5 |
| teknis | true peak <= -1,5 dBTP | OK | -2.3 | <= -1.5 |
| teknis | subtitle di dalam frame | OK | 980 | <= 1072px |
| ucapan | WER transkrip vs naskah <= 10% | OK | 0.0153 | <= 0.1 |
| ucapan | nama tempat terucap benar | OK | - | tidak ada |
| fakta | tiap fakta punya nilai mentah, cara hitung, sumber terdaftar, tanggal akses | OK | 92 | semua lengkap |
| fakta | semua angka di naskah/layar/judul terhubung ke facts.json | OK | semua cocok | 0 angka tanpa sumber |
| fakta | tidak ada angka dalam bentuk kata (tak terlacak) | OK | tidak ada | 0 |
| keunikan | kemiripan teks (TF-IDF cosine) < 0.5, di luar Short asal 0001_greenland | OK | 0.244 (vs 0004_alaska) | < 0.5 |
| keunikan | frame kunci tidak hampir identik dengan video lain (pHash) | OK | jarak min 18 bit (vs 0004_alaska) | >= 6 |
| keunikan | pilar berbeda dari video sebelumnya | OK | map_distortion (sebelumnya None: None) | berbeda |
| lisensi | semua sumber/aset terdaftar di registri dengan lisensi | OK | natural_earth; proj_lib; wikipedia; inter_font; kokoro_tts | semua terdaftar |
| lisensi | aset wajib tercatat (peta, font, suara) | OK | lengkap | lengkap |
| lisensi | atribusi wajib ada di deskripsi | OK | lengkap | lengkap |
| metadata | judul <= 100 karakter | OK | 79 | <= 100 |
| metadata | deskripsi memuat sumber | OK | True | ada |
| metadata | 3-5 hashtag | OK | 4 | 3-5 |
| metadata | status label konten AI tercatat | OK | False | tercatat |
| metadata | status draft (belum diupload) | OK | draft - belum diupload | draft |
| kebijakan | rotasi econ_geo (maks 1 per 5 video) | OK | bukan econ_geo | n/a |
| kebijakan | kesegaran data econ_geo | OK | bukan econ_geo | n/a |
| kebijakan | topik sensitif (atau persetujuan .sensitive_ok) | OK | tidak ada | 0 istilah dari sensitive_terms.yaml |
| kebijakan | area sengketa di peta diberi arsiran + label | OK | Abkhazia; Abyei; Aksai Chin; Artsakh; Arunachal Pradesh; Bara Hotii Valleys; Br. Indian Ocean Ter.; Courantyne Headwaters; Crimea; Demchok; Donetsk People's Republic; Falkland Is.; Gilgit-Baltistan; Golan Heights; Ilemi Triangle; Jammu and Kashmir; Junagadh and Manavadar; Kosovo; Kuril Is.; Lawa Headwaters; Luhansk People's Republic; N. Cyprus; North Borneo; Palestine; Samdu Valleys; Shaksam Valley; Siachen Glacier; Somaliland; South Ossetia; Tirpani Valleys; Transnistria; W. Sahara | semua scene dengan area sengketa diberi gaya |
| kebijakan | bahasa netral (kata opini/berpihak) | OK | tidak ada | 0 (peringatan saja) |
| video panjang | chapter valid (00:00, >= 3, tiap >= 10 dtk, ada di deskripsi) | OK | 8 chapter | valid |
| video panjang | visual tidak diam > 8 dtk (subtitle tidak dihitung) | OK | 7.47 dtk (scene 91) | <= 8 |
| video panjang | thumbnail 1280x720 < 2 MB | OK | 1280x720, 76 KB | 1280x720 |
| video panjang | isi baru vs 0001_greenland >= 60% kalimat | OK | 98% (133/136 kalimat) | >= 60% |

Selisih transkrip Whisper vs naskah:
- replace: naskah 'mapmakers' / terdengar 'map makers'
- replace: naskah 'gerardus' / terdengar 'jair artist'
- delete: naskah 'for sailors' / terdengar ''
- delete: naskah 'but theres a catch' / terdengar ''
- replace: naskah 'regions' / terdengar 'region'
- replace: naskah 'karl' / terdengar 'carl'
- delete: naskah 'look at the circles again' / terdengar ''
- insert: naskah '' / terdengar 'percent'
- replace: naskah 'equal area' / terdengar 'equallaria'
- delete: naskah 'and' / terdengar ''

## Deskripsi YouTube (draf)

```
Why does Greenland look as big as Africa? I measured every country on a Mercator map and again on an equal-area map, using Natural Earth data. On Mercator, Greenland is inflated about 16.3 times and covers about 106% of Africa's area; in reality it is about 7%. We compare Mercator (1569), Mollweide (1805), Robinson (1963), Winkel Tripel (1921) and Equal Earth (2018), and find out why the DR Congo is actually about 7% bigger than Greenland.

Sources:
- Map data: Natural Earth (public domain), Admin 0 Countries 1:50m - naturalearthdata.com
- Areas calculated by Mapwise: true area in an equal-area projection (EPSG:6933; Antarctica in Equal Earth EPSG:8857), Mercator area in Web Mercator (EPSG:3857). Projection math: PROJ (via pyproj).
- Historical dates: Wikipedia (CC BY-SA 4.0) articles on the Mercator, Mollweide, Winkel tripel, Robinson and Equal Earth projections.
- Projection math: PROJ (via pyproj).
- Narration: AI-generated voice (Kokoro TTS).

Chapters:
00:00 Intro
00:21 What is a map projection?
01:05 Mercator: built for sailors
02:04 How big is the distortion?
03:47 Better ways to flatten the world
05:23 The real sizes
06:23 The comparison nobody expects
07:36 Which map to trust?

#maps #geography #mercator #dataviz
```

## Review manual pemilik

- [ ] Tonton video penuh dengan suara: tempo, transisi, tidak ada frame aneh
- [ ] Dengarkan pelafalan semua nama tempat
- [ ] Cocokkan angka di layar dengan facts.json dan sumbernya
- [ ] Pastikan peta/visual tidak menyesatkan (proyeksi, warna, skala)
- [ ] Judul jujur dan sesuai isi (bukan clickbait)
- [ ] Deskripsi: sumber + atribusi benar, hashtag relevan
- [ ] Bila ada area sengketa di peta: pastikan arsiran + label netral, tanpa klaim kepemilikan
- [ ] Untuk econ_geo: cek tahun data, sumber, dan bahasa netral (tanpa opini politik)
- [ ] Putuskan label konten AI (umumnya tidak perlu untuk grafis peta; suara AI dicantumkan di deskripsi)
- [ ] Setujui atau tolak untuk upload (upload hanya setelah persetujuan pemilik)
