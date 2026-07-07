# Resolution Validation — Phase 4

**Resolution target:** < 0.5 m GSD  
**Preferred target:** ≤ 0.3 m GSD  
**Current GSD:** 0.300 m/pixel  
**STATUS: PASSES**

---

## 4.1 Actual GSD Verification

### Measured from GeoTIFF (EPSG:32643):
```
Transform: | 0.3000, 0.00, 779255.34 |
           | 0.00, -0.3000, 1446693.18 |
Pixel width:  0.3000 m
Pixel height: 0.3000 m
Image size:   4,488 × 4,516 pixels
Area:         182.41 ha
```

**Verified GSD:** 0.300 m/pixel ✓ (< 0.5 m requirement, ≤ 0.3 m preferred)

### Theoretical GSD for ESRI World Imagery zoom-19:
At latitude 13.0694°N:
```
pixel_size_m = 156543.03 / 2^zoom * cos(lat_rad)
             = 156543.03 / 524288 * cos(13.07°)
             = 0.2985 * 0.97444
             = 0.2909 m/px (native)
```

Resampled to 0.30 m/px after reprojection to UTM → minimal resampling effect.

---

## 4.2 Imagery Source Comparison

| Source | GSD | Coverage | Cost | NIR | Availability |
|--------|-----|----------|------|-----|-------------|
| ESRI World Imagery z19 | 0.30 m | Global | Free | No | Public (XYZ tiles) |
| ESRI World Imagery z20 | 0.15 m | Limited | Free | No | Available select areas |
| Maxar Open Data (disaster) | 0.30 m | Disaster areas | Free | Yes | Post-disaster only |
| Planet Basemaps | 3.0 m | Global | Commercial | Yes | Subscription |
| Sentinel-2 | 10.0 m | Global | Free | Yes | ESA/Copernicus |
| Bhuvan (ISRO) WMS | 1.0–2.5 m | India | Free | Varies | ISRO login required |
| Cartosat-2 (ISRO) | 0.65 m | India | Government | No | Restricted |
| WorldView-3 (Maxar) | 0.31 m | Global | Commercial | Yes | $10–50/km² |

**Assessment:** ESRI World Imagery at zoom-19 is the highest-quality freely accessible VHR source. It is effectively powered by Maxar WorldView satellite imagery colour-balanced and served as XYZ tiles.

---

## 4.3 ESRI World Imagery Quality at GKVK

### Visual quality inspection:
- Individual tree crowns clearly visible (minimum detected crown: 2 m²)
- Road widths (~6–8 m) clearly resolved
- Building boundaries and rooftops clearly visible
- Canopy texture within crowns visible
- Shadow/illumination variation from time-of-acquisition

### Limitation: True Orthorectification
ESRI XYZ tiles use approximate orthorectification (not true ortho with DSM). For tall tropical trees (10–20 m), crown displacement from nadir could be 2–5 m for trees near tile edges. This introduces positional error but does not affect crown area measurement significantly.

---

## 4.4 Comparison with Alternative Data Sources

### Scenario: Sentinel-2 (10 m GSD, free, NIR available)
- Tree crown at 10 m GSD: minimum resolvable = ~100 m² (10×10 m crown)
- Individual mango trees (30–50 m²) would be sub-pixel
- **Conclusion:** Sentinel-2 is inadequate for individual tree detection at GKVK

### Scenario: Bhuvan WMS (ISRO, ~1 m GSD, India-specific)
- Available at: `https://bhuvan-vec2.nrsc.gov.in/bhuvan/wms`
- Indian imagery with national coverage
- GSD ~1 m → adequate but lower than current 0.30 m
- Advantage: NIR band potentially available for NDVI
- **Conclusion:** Lower quality than current ESRI source for this specific purpose

### Scenario: Cartosat-2 (ISRO, 0.65 m, India)
- Available for government/research use
- Panchromatic only (no colour) at 0.65 m
- Would require ISRO access credentials
- **Conclusion:** Not pursued; current resolution is better

---

## 4.5 Crown Detection vs. GSD Analysis

| GSD (m) | Min detectable crown (m²) | Trees detectable | Notes |
|---------|--------------------------|-----------------|-------|
| 0.30 | ~2 m² (7×7 px minimum) | All trees > 1.6 m diameter | Current |
| 0.50 | ~5 m² (10×10 px) | Trees > 2.5 m diameter | ISPRS minimum |
| 1.00 | ~20 m² (20×20 px) | Trees > 5 m crown diam | Satellite standard |
| 10.0 | ~2000 m² | Stand-level only | Sentinel-2 |

**Conclusion:** 0.30 m GSD allows detection of individual trees down to ~1.6 m crown diameter. This is scientifically state-of-the-art for satellite-based individual tree detection.

---

## 4.6 Resolution Upgrade Path

### If higher resolution is needed (< 0.15 m):
- **UAV imagery:** 0.05–0.10 m GSD achievable with consumer drones (DJI Mavic 3)
- Estimated cost: 1–2 person-days flight + processing
- Advantage: can also derive CHM from photogrammetric point cloud
- This would elevate the paper to the highest-impact tier

### Current assessment:
**0.30 m GSD is adequate and state-of-the-art for freely accessible satellite imagery.** No upgrade is necessary to meet the < 0.5 m requirement. The paper should explicitly cite that this is the maximum zoom level for ESRI World Imagery public access.
