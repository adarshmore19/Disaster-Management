export const MOTION_EASE_OUT_EXPO = [0.22, 1, 0.36, 1] as const;

export const MOTION_DURATION = {
  micro: 0.16,
  fast: 0.24,
  base: 0.48,
  hero: 0.56,
  data: 0.62,
} as const;

export const MOTION_STAGGER = {
  tight: 0.06,
  base: 0.085,
} as const;

export const MOTION_SPRING_SNAPPY = {
  type: "spring",
  stiffness: 420,
  damping: 36,
} as const;

export const MOTION_SPRING_GENTLE = {
  type: "spring",
  stiffness: 260,
  damping: 30,
} as const;
