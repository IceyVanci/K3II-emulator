# K-3 II Manual Menu List - ASCII extract (PDF pp.22-28 / printed pp.20-26)

Source: `_analysis/refs/k-3-2.txt` menu-list block (lines 1889-2622; page markers PAGE 22 ... PAGE 28), cross-checked against rendered `_analysis/refs/k-3-2.pdf` pages 22-28. Read-only analysis; only this file was written.

Scope: Rec. Mode tabs A1-A4, Playback B1, Movie C1, Set-up D1-D4, Custom Setting E1-E4.

## 0. How to read the tables

- Tier L1 = a top-level label in the first item column (a group header counts as one L1 label). Tier L2 = a row nested under that label. `n.m` is the m-th L2 row under L1 item n.
- Default = the printed "Default Setting" cell. `+/-` is the printed plus-minus sign; `-` is the printed en dash (a dash default or a dash page ref), normalized to ASCII. `[group]` means the row is a group label and has no default of its own (defaults are on its L2 rows).
- Page ref = the manual's printed "Page" column (internal cross reference, e.g. `p.81`). Tab pages are given in each heading as PDF page / printed footer page.
- txt line = 1-based line in `_analysis/refs/k-3-2.txt` where the item label starts (first line of a wrapped label).
- Function prose is not transcribed; this extract covers labels, hierarchy, defaults, page refs and source lines.
- `[...]` in a Default cell marks a pictogram/badge, not text; see section 7.

## 1. Special checks requested

- **A1 top-level: YES, 7 labels, Exposure Mode *1 is the first.** Order: (1) Exposure Mode *1, (2) Memory Card Options *2, (3) Image Capture Settings (group), (4) AF Assist Light *2, (5) Digital Filter *2, (6) HDR Capture (group), (7) Pixel Shift Resolution *2.
- **Image Capture Settings: YES, 4 subitems.** File Format *2 (JPEG); JPEG Recorded Pixels *2 ([boxed L]); JPEG Quality *2 ([3 filled stars]); RAW File Format (PEF). All share the merged page ref p.37.
- **A4 E-Dial Programming is an L1 (top-level) label**, listed as A4 item 3. Under it the manual nests the 12 exposure-mode rows and "Rotation Direction" (L2). The 12-row default grid is reproduced in "E-Dial Programming detail" below.
- **Playback: only B1. No B2 exists.** B1 appears at txt 2265 (PDF p.25) and again at 2295 (PDF p.26, continuation); no B2-B9 label appears in txt lines 1889-2622.
- **Movie: only C1. No C2 exists.** C1 appears at txt 2229 (PDF p.25); no C2-C9 label appears in txt lines 1889-2622. In the printed manual Movie C1 comes BEFORE Playback B1.
- **Custom Setting: four tabs, keyed here E1-E4** (PDF p.27-28). Note: the txt/PDF text layer encodes them E1-E4, but the rendered page shows C1-C4 (margin glyph, font INGPE100; rendered prose also reads `C1 menu`, e.g. PDF p.41). Section keys below keep E1-E4 to match the request; the printed form is C1-C4 (E1=C1, E2=C2, E3=C3, E4=C4) and content is unambiguous.

### Tab inventory (PDF page order)

| Tab | PDF page(s) | printed page(s) | txt section lines | txt tab-label line(s) |
| --- | --- | --- | --- | --- |
| A1 | 22 | 20 | 1889-1953 | 1900 |
| A2 | 22-23 | 20-21 | 1954-2033 | 1954, 1981 |
| A3 | 23 | 21 | 2034-2101 | 2034 |
| A4 | 24-25 | 22-23 | 2102-2222 | 2102, 2208 |
| C1 | 25 | 23 | 2223-2258 | 2229 |
| B1 | 25-26 | 23-24 | 2259-2313 | 2265, 2295 |
| D1 | 26 | 24 | 2314-2365 | 2320 |
| D2 | 26-27 | 24-25 | 2366-2416 | 2366, 2411 |
| D3 | 27 | 25 | 2417-2442 | 2417 |
| D4 | 27 | 25 | 2443-2471 | 2443 |
| E1 | 27 | 25 | 2472-2519 | 2478 |
| E2 | 28 | 26 | 2520-2552 | 2520 |
| E3 | 28 | 26 | 2553-2585 | 2553 |
| E4 | 28 | 26 | 2586-2622 | 2586 |

## 2. Rec. Mode Menus (PDF pp.22-25)

### A1 - Rec. Mode - PDF p.22 / printed p.20 - txt 1889-1953 (A1 at 1900)

| # | Tier | Item label (as printed) | Default Setting | Page ref | txt line |
| --- | --- | --- | --- | --- | --- |
| 1 | L1 | Exposure Mode *1 | P | p.81 | 1901 |
| 2 | L1 | Memory Card Options *2 | Sequential Use | p.37 | 1906 |
| 3 | L1 | Image Capture Settings **(group)** | [group] | p.37 | 1911 |
| 3.1 | L2 | File Format *2 | JPEG | p.37 | 1914 |
| 3.2 | L2 | JPEG Recorded Pixels *2 | [boxed L] | p.37 | 1918 |
| 3.3 | L2 | JPEG Quality *2 | [3 filled stars] | p.37 | 1922 |
| 3.4 | L2 | RAW File Format | PEF | p.37 | 1925 |
| 4 | L1 | AF Assist Light *2 | On | p.44 | 1929 |
| 5 | L1 | Digital Filter *2 | No Filter | p.58 | 1933 |
| 6 | L1 | HDR Capture **(group)** | [group] | p.59 | 1937 |
| 6.1 | L2 | HDR Capture *2 | Off | p.59 | 1939 |
| 6.2 | L2 | Exposure Bracket Value *2 | +/-2EV | p.59 | 1943 |
| 6.3 | L2 | Auto Align | On | p.59 | 1946 |
| 7 | L1 | Pixel Shift Resolution *2 | Off | p.60 | 1949 |

### A2 - Rec. Mode - PDF pp.22-23 / printed pp.20-21 - txt 1954-2033 (A2 at 1954, repeated 1981)

| # | Tier | Item label (as printed) | Default Setting | Page ref | txt line |
| --- | --- | --- | --- | --- | --- |
| 1 | L1 | Lens Correction **(group)** | [group] | p.60 | 1955 |
| 1.1 | L2 | Distortion Correction *2 | Off | p.60 | 1957 |
| 1.2 | L2 | Peripheral Illumin. Corr. *2 | Off | p.60 | 1962 |
| 1.3 | L2 | Lat-Chromatic-Ab Adj | On | p.60 | 1966 |
| 1.4 | L2 | Diffraction Correction | On | p.60 | 1971 |
| 2 | L1 | D-Range Settings **(group)** | [group] | p.59 | 1982 |
| 2.1 | L2 | Highlight Correction *2 | Auto | p.59 | 1984 |
| 2.2 | L2 | Shadow Correction *2 | Auto | p.59 | 1990 |
| 3 | L1 | ISO AUTO Setting *2 | ISO 100 to ISO 3200/Standard | p.41 | 1995 |
| 4 | L1 | High-ISO NR *2 | Auto | p.42 | 2001 |
| 5 | L1 | Slow Shutter Speed NR *2 | Auto | p.39 | 2006 |
| 6 | L1 | Program Line | Normal | p.39 | 2011 |
| 7 | L1 | GPS **(group)** | [group] | see children | 2015 |
| 7.1 | L2 | GPS Logging | 15sec./1hr./SD1 | p.64 | 2016 |
| 7.2 | L2 | ASTROTRACER | Off | p.65 | 2021 |
| 7.3 | L2 | Calibration | - | p.63 | 2024 |
| 7.4 | L2 | Additional Settings | On/On | p.63 | 2028 |

### A3 - Rec. Mode - PDF p.23 / printed p.21 - txt 2034-2101 (A3 at 2034)

| # | Tier | Item label (as printed) | Default Setting | Page ref | txt line |
| --- | --- | --- | --- | --- | --- |
| 1 | L1 | Live View **(group)** | [group] | see children | 2035 |
| 1.1 | L2 | Contrast AF *2 | Face Detection | p.46 | 2036 |
| 1.2 | L2 | Focus Peaking *2 | Off | p.46 | 2040 |
| 1.3 | L2 | Grid Display | Off | p.11 | 2046 |
| 1.4 | L2 | Histogram Display | Off | p.11 | 2050 |
| 1.5 | L2 | Highlight Alert | Off | p.11 | 2054 |
| 1.6 | L2 | Composition Adjust. | Off | p.61 | 2057 |
| 2 | L1 | Electronic Level **(group)** | [group] | see children | 2063 |
| 2.1 | L2 | Viewfinder | Off | p.17 | 2065 |
| 2.2 | L2 | Live View | On | p.11 | 2070 |
| 3 | L1 | Horizon Correction | Off | - | 2074 |
| 4 | L1 | AA Filter Simulator *2 | Off | p.61 | 2078 |
| 5 | L1 | Shake Reduction *2 | On | - | 2082 |
| 6 | L1 | Input Focal Length | 35mm | p.90 | 2086 |

### A4 - Rec. Mode - PDF pp.24-25 / printed pp.22-23 - txt 2102-2222 (A4 at 2102 and 2208)

| # | Tier | Item label (as printed) | Default Setting | Page ref | txt line |
| --- | --- | --- | --- | --- | --- |
| 1 | L1 | Instant Review **(group)** | [group] | p.34 | 2103 |
| 1.1 | L2 | Display Time | 1sec. | p.34 | 2105 |
| 1.2 | L2 | Zoom Review | On | p.34 | 2109 |
| 1.3 | L2 | Save RAW Data | On | p.34 | 2112 |
| 1.4 | L2 | Delete | On | p.34 | 2115 |
| 1.5 | L2 | Histogram Display | Off | p.34 | 2118 |
| 1.6 | L2 | Highlight Alert | Off | p.34 | 2122 |
| 2 | L1 | Digital Preview **(group)** | [group] | p.48 | 2125 |
| 2.1 | L2 | Zoom Review | On | p.48 | 2127 |
| 2.2 | L2 | Save Preview Image | On | p.48 | 2131 |
| 2.3 | L2 | Histogram Display | Off | p.48 | 2135 |
| 2.4 | L2 | Highlight Alert | Off | p.48 | 2139 |
| 3 | L1 | E-Dial Programming **(group)** | [group] | p.78 | 2142 |
| 3.1 | L2 | Rotation Direction | Rotate Right | p.78 | 2171 |
| 3.2 | L2 | Exposure-mode grid: 12 rows (see E-Dial detail table) | see detail | p.78 | 2145-2170 |
| 4 | L1 | Button Customization **(group)** | [group] | p.78 | 2175 |
| 4.1 | L2 | RAW/Fx Button | One Push File Format | p.78 | 2178 |
| 4.2 | L2 | AF Button | Enable AF1 | p.78 | 2183 |
| 4.3 | L2 | Preview Dial | Optical Preview | p.78 | 2186 |
| 5 | L1 | Memory | On for settings other than Digital Filter, HDR Capture, and Pixel Shift Resolution | p.82 | 2209 |
| 6 | L1 | Save USER Mode | - | p.80 | 2218 |

A4 subitem arithmetic for the statistics: Instant Review 6 + Digital Preview 4 + E-Dial Programming 13 (12 mode rows + Rotation Direction) + Button Customization 3 = 26. Rows 3.1/3.2 above abbreviate E-Dial Programming; full 12-row defaults follow.

#### E-Dial Programming detail (A4 item 3; PDF p.24 / printed p.22; Page column p.78; txt 2142-2174)

Printed Function text: "Sets the [front e-dial icon] / [rear e-dial icon] / [M button icon] operation for each exposure mode." (txt 2146 reads the three icons as Q / R / M.) The Default Setting is a triple: operation for the front e-dial, rear e-dial, and M button.

| Mode row (as printed) | Default Setting, printed as Q, R, M triple | txt lines (label / default) |
| --- | --- | --- |
| P | Tv, Av, ->P | 2145 / 2147 |
| Sv | -, ISO, - | 2149 / 2150 |
| Tv | Tv, -, - | 2151 / 2152 |
| Av | -, Av, - | 2153 / 2154 |
| TAv | Tv, Av, P LINE | 2155 / 2156 |
| M | Tv, Av, P LINE | 2157 / 2158 |
| B | -, Av, - | 2159 / 2160 |
| X | -, Av, - | 2161 / 2162 |
| [movie-camera icon] P | -, -, - | 2163 / 2164 |
| [movie-camera icon] Av | -, Av, P LINE | 2165 / 2166 |
| [movie-camera icon] TAv | Tv, Av, P LINE | 2167 / 2168 |
| [movie-camera icon] M | Tv, Av, P LINE | 2169 / 2170 |

- Row 1 P default `Tv, Av, ->P`: the printed glyph before P is a right-pointing arrow (manual p.78 calls it "Return to P Mode"); ASCII `->P` is used here.
- `P LINE`: LINE is printed in small capitals after P (Program Line).
- The last 4 mode rows are printed with a movie-camera pictogram followed by P, Av, TAv, M; no text mode name is printed in the mode column. They are recorded here literally as `[movie-camera icon] <letter>` and are NOT expanded to a guessed name.
- The next L2 row after the 12 mode rows is Rotation Direction (txt 2171-2174): default Rotate Right; page ref p.78.

## 3. Playback Menu (PDF pp.25-26)

### B1 - Playback Menu - PDF pp.25-26 / printed pp.23-24 - txt 2259-2313 (B1 at 2265, repeated 2295)

| # | Tier | Item label (as printed) | Default Setting | Page ref | txt line |
| --- | --- | --- | --- | --- | --- |
| 1 | L1 | Slideshow **(group)** | [group] | p.69 | 2266 |
| 1.1 | L2 | Display Duration | 3sec. | p.69 | 2267 |
| 1.2 | L2 | Screen Effect | Off | p.69 | 2270 |
| 1.3 | L2 | Repeat Playback | Off | p.69 | 2273 |
| 1.4 | L2 | Auto Movie Playback | On | p.69 | 2276 |
| 2 | L1 | Quick Zoom | Off | p.36 | 2280 |
| 3 | L1 | Highlight Alert | Off | - | 2296 |
| 4 | L1 | Auto Image Rotation | On | p.69 | 2301 |
| 5 | L1 | Protect All Images | - | p.82 | 2306 |
| 6 | L1 | Delete All Images | - | - | 2310 |

No B2 tab exists (see Special checks).

## 4. Movie Menu (PDF p.25)

### C1 - Movie Menu - PDF p.25 / printed p.23 - txt 2223-2258 (Movie Menu heading 2223; C1 at 2229)

| # | Tier | Item label (as printed) | Default Setting | Page ref | txt line |
| --- | --- | --- | --- | --- | --- |
| 1 | L1 | Exposure Setting *1 | Program AE | p.40 | 2230 |
| 2 | L1 | Memory Card Options *1 | SD1 | p.37 | 2234 |
| 3 | L1 | Movie Capture Settings *1 | [FullHD]/30p | p.37 | 2239 |
| 4 | L1 | Recording Sound Level *1 | Auto | - | 2243 |
| 5 | L1 | Digital Filter *1 | No Filter | p.58 | 2247 |
| 6 | L1 | HDR Capture *1 | Off | p.59 | 2251 |
| 7 | L1 | Movie SR *1 | On | - | 2255 |

No C2 tab exists. All 7 rows carry the single Movie Menu footnote `*1` (see section 7).

## 5. Set-up Menus (PDF pp.26-27)

### D1 - Set-up Menu - PDF p.26 / printed p.24 - txt 2314-2365 (Set-up heading 2314; D1 at 2320)

| # | Tier | Item label (as printed) | Default Setting | Page ref | txt line |
| --- | --- | --- | --- | --- | --- |
| 1 | L1 | Language/言語 | English | p.31 | 2321 |
| 2 | L1 | Date Adjustment | 01/01/2015 | p.32 | 2325 |
| 3 | L1 | World Time | Hometown | p.81 | 2329 |
| 4 | L1 | Text Size | Standard | p.32 | 2334 |
| 5 | L1 | Sound Effects | Volume 3/All On | - | 2338 |
| 6 | L1 | LCD Display **(group)** | [group] | see children | 2345 |
| 6.1 | L2 | Guide Display | On | p.34 | 2347 |
| 6.2 | L2 | Auto Screen Rotation | On | p.13 | 2351 |
| 6.3 | L2 | Display Color | 1 | p.12 | 2357 |
| 7 | L1 | LCD Display Settings | 0 | - | 2362 |

### D2 - Set-up Menu - PDF pp.26-27 / printed pp.24-25 - txt 2366-2416 (D2 at 2366, repeated 2411)

| # | Tier | Item label (as printed) | Default Setting | Page ref | txt line |
| --- | --- | --- | --- | --- | --- |
| 1 | L1 | USB Connection | MSC | p.71 | 2367 |
| 2 | L1 | HDMI Out | Auto | p.70 | 2371 |
| 3 | L1 | Folder Name | Date | p.83 | 2376 |
| 4 | L1 | Create New Folder | - | p.84 | 2380 |
| 5 | L1 | File Name | IMGP/_IMG | p.84 | 2384 |
| 6 | L1 | File No. **(group)** | [group] | p.85 | 2388 |
| 6.1 | L2 | Sequential Numbering | On | p.85 | 2389 |
| 6.2 | L2 | Reset File Number | - | p.85 | 2395 |
| 7 | L1 | Copyright Information | Off | p.85 | 2412 |

### D3 - Set-up Menu - PDF p.27 / printed p.25 - txt 2417-2442 (D3 at 2417)

| # | Tier | Item label (as printed) | Default Setting | Page ref | txt line |
| --- | --- | --- | --- | --- | --- |
| 1 | L1 | Flicker Reduction | 50Hz | - | 2418 |
| 2 | L1 | Auto Power Off | 1min. | p.31 | 2422 |
| 3 | L1 | Select Battery | Auto Select/Auto-detect | p.29 | 2427 |
| 4 | L1 | Wireless Memory Card | - | p.86 | 2433 |
| 5 | L1 | Reset | - | - | 2437 |

### D4 - Set-up Menu - PDF p.27 / printed p.25 - txt 2443-2471 (D4 at 2443)

| # | Tier | Item label (as printed) | Default Setting | Page ref | txt line |
| --- | --- | --- | --- | --- | --- |
| 1 | L1 | Pixel Mapping | - | p.92 | 2444 |
| 2 | L1 | Dust Alert | - | p.93 | 2448 |
| 3 | L1 | Dust Removal | - | p.92 | 2453 |
| 4 | L1 | Sensor Cleaning | - | p.93 | 2458 |
| 5 | L1 | Format | - | p.33 | 2463 |
| 6 | L1 | Firmware Info/Options | - | - | 2467 |

## 6. Custom Setting Menus (PDF pp.27-28)

The PDF text layer / k-3-2.txt encodes the tab code as E1-E4; the rendered page shows C1-C4 (margin glyph font INGPE100; rendered prose too, e.g. PDF p.41 says `C1 menu`). Section keys keep E1-E4 to match the request; printed form = C1-C4 (E1=C1, E2=C2, E3=C3, E4=C4). Items are numbered 1-26 exactly as printed.

### E1 - Custom Setting Menu - PDF p.27 / printed p.25 - txt 2472-2519 (Custom Setting heading 2472; E1 at 2478)

| # | Tier | Item label (as printed) | Default Setting | Page ref | txt line |
| --- | --- | --- | --- | --- | --- |
| 1 | L1 | 1. EV Steps | 1/3 EV Steps | p.39 | 2479 |
| 2 | L1 | 2. Sensitivity Steps | 1 EV Step | p.41 | 2483 |
| 3 | L1 | 3. Meter Operating Time | 10sec. | - | 2487 |
| 4 | L1 | 4. AE-L with AF Locked | Off | - | 2491 |
| 5 | L1 | 5. Link AE and AF Point | Off | - | 2495 |
| 6 | L1 | 6. Auto EV Compensation | Off | - | 2499 |
| 7 | L1 | 7. Bulb (B) Mode Options | Type1 | - | 2504 |

### E2 - Custom Setting Menu - PDF p.28 / printed p.26 - txt 2520-2552 (E2 at 2520)

| # | Tier | Item label (as printed) | Default Setting | Page ref | txt line |
| --- | --- | --- | --- | --- | --- |
| 1 | L1 | 8. Bracketing Order | 0 - + | p.51 | 2521 |
| 2 | L1 | 9. One-Push Bracketing | Off | p.51 | 2525 |
| 3 | L1 | 10. WB Adjustable Range | Fixed | p.55 | 2529 |
| 4 | L1 | 11. WB When Using Flash | Auto White Balance | p.55 | 2534 |
| 5 | L1 | 12. AWB in Tungsten Light | Strong Correction | p.55 | 2539 |
| 6 | L1 | 13. Color Temperature Steps | Kelvin | p.56 | 2545 |
| 7 | L1 | 14. Superimpose AF Area | On | p.16 | 2549 |

### E3 - Custom Setting Menu - PDF p.28 / printed p.26 - txt 2553-2585 (E3 at 2553)

| # | Tier | Item label (as printed) | Default Setting | Page ref | txt line |
| --- | --- | --- | --- | --- | --- |
| 1 | L1 | 15. AF.S Setting | Focus-priority | p.45 | 2554 |
| 2 | L1 | 16. 1st Frame Action in AF.C | Release-priority | p.45 | 2559 |
| 3 | L1 | 17. Action in AF.C Continuous | Focus-priority | p.45 | 2564 |
| 4 | L1 | 18. Hold AF Status | Off | p.45 | 2568 |
| 5 | L1 | 19. AF with Remote Control | Off | p.50 | 2573 |
| 6 | L1 | 20. Color Space | sRGB | - | 2578 |
| 7 | L1 | 21. LCD Panel Illumination | High | p.17 | 2582 |

### E4 - Custom Setting Menu - PDF p.28 / printed p.26 - txt 2586-2622 (E4 at 2586; table ends 2621)

| # | Tier | Item label (as printed) | Default Setting | Page ref | txt line |
| --- | --- | --- | --- | --- | --- |
| 1 | L1 | 22. Save Rotation Info | On | p.69 | 2587 |
| 2 | L1 | 23. Save Menu Location | Reset Menu Location | p.19 | 2591 |
| 3 | L1 | 24. Catch-in Focus | Off | - | 2597 |
| 4 | L1 | 25. AF Fine Adjustment | Off | p.47 | 2603 |
| 5 | L1 | 26. Using Aperture Ring | Disable | p.89 | 2608 |
| 6 | L1 | Reset Custom Functions | - | - | 2613 |

## 7. Footnotes, symbol notes and known uncertainties

### Footnotes printed on PDF p.25 / printed p.23 (txt 2202-2207)

- `*1` The function appears only when the mode dial is set to U1, U2, or U3.
- `*2` The function can also be set from the control panel.
- `*1` The function can also be set from the control panel.  (separate Movie Menu footnote)

Applied footnote marks: A1 Exposure Mode `*1` uses the first note; the `*2` labels on A1/A2/A3 use the second note; all seven C1 labels' `*1` uses the Movie Menu note. Footnote wording above is from the rendered page; the text layer prints U1/U2/U3 as O/P/Q (txt 2203, 2219) and cannot be used verbatim.

### Icon-only defaults and printed symbols

- A1 `JPEG Recorded Pixels *2` default: a square box containing capital L -> `[boxed L]`. (Text layer emits `q`.)
- A1 `JPEG Quality *2` default: three filled black stars -> `[3 filled stars]`. (Text layer emits `m`.)
- C1 `Movie Capture Settings *1` default: a bordered "FullHD" badge followed by `/30p` -> `[FullHD]/30p`. (Text layer emits `u/30p`.)
- A4 E-Dial rows 9-12: movie-camera pictogram + P / Av / TAv / M -> `[movie-camera icon] P`, etc. (see E-Dial detail).
- A4 E-Dial P row default `Tv, Av, ->P`: arrow glyph normalized to `->`; `P LINE` = P followed by small-cap LINE.
- `Language/言語` is the only non-ASCII label; transcribed as printed.
- `[group]` marks a group header whose default is on its subitems; `see children` in the Page ref column marks a group whose children have different page refs.
- A dash (`-`) in a Default cell is the printed en dash. The block does not define whether it means "none", "not applicable" or "no default"; it is transcribed literally.

### Text-layer hazards (why the PDF was also checked)

- The txt extraction scrambles column order and some embedded-font glyphs. Examples: txt 1904 shows `G` for the printed Exposure Mode default `P`; txt 2203/2219 show `O, P, or Q` for `U1, U2, or U3`; E-Dial labels/defaults in txt 2145-2170 look like G/H/I/J/... and `GLINE` instead of P/Sv/Tv/Av/... and `P LINE`; dash glyphs read as mojibake (`�C`).
- All labels, defaults, page refs and hierarchy in this file were checked against rendered PDF pages 22-28; do not trust the raw txt glyphs for those fields. txt line numbers are still a reliable index to the right rows.
- `k-3-2.txt` puts Movie C1 before Playback B1; the tab inventory above does the same.
- The Custom Setting tab: text layer says E1-E4, rendered page shows C1-C4 (margin and prose). See section 6.

### Known uncertainties / explicitly unresolved

1. Icon-only defaults: `[boxed L]`, `[3 filled stars]`, `[FullHD]/30p`, and the four movie-camera pictogram mode rows have no plain-text glyph names in the text layer; descriptions are visual only. Exact icon codepoints/name are not asserted.
2. The four `[movie-camera icon] + letter` E-Dial mode rows have no printed textual mode name in the menu table, so their official names are not expanded/guessed.
3. Meaning of the dash default: printed exactly, semantics not specified in this block.
4. Custom Setting tab code: text layer says E1-E4; rendered page (margin glyph and prose) reads C1-C4 (font INGPE100). Content boundaries are unambiguous from the table layout; this is a naming/glyph mismatch only.
5. Footnote U1/U2/U3: read from the page image; text layer is wrong. Not a content uncertainty, but do not quote the txt wording.

## 8. Statistics

Count rule: top-level = Tier L1 labels (group headers included); subitems = Tier L2 rows. "Without 12 mode rows" excludes the 12 E-Dial mode rows, which are the nested E-Dial grid rather than ordinary submenu rows.

| Tab | top-level (L1) | subitems (L2) | group detail |
| --- | ---: | ---: | --- |
| A1 | 7 | 7 | Image Capture Settings 4; HDR Capture 3 |
| A2 | 7 | 10 | Lens Correction 4; D-Range Settings 2; GPS 4 |
| A3 | 6 | 8 | Live View 6; Electronic Level 2 |
| A4 | 6 | 26 | Instant Review 6; Digital Preview 4; E-Dial Programming 13 (12 mode rows + Rotation Direction); Button Customization 3 |
| B1 | 6 | 4 | Slideshow 4 |
| C1 | 7 | 0 | - |
| D1 | 7 | 3 | LCD Display 3 |
| D2 | 7 | 2 | File No. 2 |
| D3 | 5 | 0 | - |
| D4 | 6 | 0 | - |
| E1 | 7 | 0 | - |
| E2 | 7 | 0 | - |
| E3 | 7 | 0 | - |
| E4 | 6 | 0 | - |
| **Total** | **91** | **60** | A4 subitems without the 12 E-Dial mode rows: 14 (total 48) |

Category subtotals: Rec. Mode A1-A4 = 26 L1 / 51 L2; Playback B1 = 6 / 4; Movie C1 = 7 / 0; Set-up D1-D4 = 25 / 5 (D1 7/3, D2 7/2, D3 5/0, D4 6/0); Custom E1-E4 = 27 / 0 (7,7,7,6). All add to 91 L1 / 60 L2 (48 L2 if the 12 E-Dial mode rows are not counted as subitems).
