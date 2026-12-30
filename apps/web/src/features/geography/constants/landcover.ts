export interface LandcoverMetaItem {
  key: string;
  label: string;
  color: string;
}

export const LANDCOVER_META: LandcoverMetaItem[] = [
  { key: "landcover_cropland_frac", label: "Cropland (40)", color: "#D99B26" },
  { key: "landcover_tree_cover_frac", label: "Tree Cover (10)", color: "#2D6A4F" },
  { key: "landcover_grassland_frac", label: "Grassland (30)", color: "#74A57F" },
  { key: "landcover_shrubland_frac", label: "Shrubland (20)", color: "#B08968" },
  { key: "landcover_water_frac", label: "Permanent Water (80)", color: "#1D4D8B" },
  { key: "landcover_builtup_frac", label: "Built-up (50)", color: "#64748B" },
  { key: "landcover_bare_sparse_frac", label: "Bare / Sparse (60)", color: "#94A3B8" },
  { key: "landcover_wetland_frac", label: "Wetland (90)", color: "#0F766E" },
];

export const DISTRICT_LANDCOVER_MEANS = [
  { label: "Cropland", pct: 68.3, color: "#D99B26" },
  { label: "Tree Cover", pct: 14.1, color: "#2D6A4F" },
  { label: "Grassland", pct: 11.7, color: "#74A57F" },
  { label: "Shrub / Other", pct: 4.2, color: "#9E8D74" },
  { label: "Water", pct: 1.7, color: "#1D4D8B" },
] as const;

