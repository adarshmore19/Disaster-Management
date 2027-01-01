"use client";

import React from "react";
import { motion, useReducedMotion, type HTMLMotionProps } from "motion/react";
import {
  MOTION_DURATION,
  MOTION_EASE_OUT_EXPO,
  MOTION_STAGGER,
} from "@/lib/motion";

const heroContainerVariants = {
  hidden: {},
  visible: {
    transition: {
      staggerChildren: MOTION_STAGGER.base,
    },
  },
};

const heroItemVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: {
    opacity: 1,
    y: 0,
    transition: {
      duration: MOTION_DURATION.hero,
      ease: MOTION_EASE_OUT_EXPO,
    },
  },
};

export function HeroSequence({
  children,
  className = "",
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <motion.div
      variants={heroContainerVariants}
      initial="hidden"
      animate="visible"
      className={className}
    >
      {children}
    </motion.div>
  );
}

export function HeroRevealItem({
  children,
  className = "",
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <motion.div variants={heroItemVariants} className={className}>
      {children}
    </motion.div>
  );
}

export function ScrollRevealSection({
  children,
  className = "",
  delay = 0,
  immediate = false,
  ...props
}: HTMLMotionProps<"section"> & {
  delay?: number;
  immediate?: boolean;
}) {
  const prefersReducedMotion = useReducedMotion();

  if (immediate || prefersReducedMotion) {
    return (
      <motion.section
        initial={prefersReducedMotion ? false : { opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{
          duration: prefersReducedMotion ? 0 : MOTION_DURATION.base,
          delay: prefersReducedMotion ? 0 : delay,
          ease: MOTION_EASE_OUT_EXPO,
        }}
        className={className}
        {...props}
      >
        {children}
      </motion.section>
    );
  }

  return (
    <motion.section
      initial={{ opacity: 0, y: 20 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.08 }}
      transition={{
        duration: MOTION_DURATION.base,
        delay,
        ease: MOTION_EASE_OUT_EXPO,
      }}
      className={className}
      {...props}
    >
      {children}
    </motion.section>
  );
}

export function PageTransition({
  children,
  routeKey,
  className = "",
}: {
  children: React.ReactNode;
  routeKey: string;
  className?: string;
}) {
  return (
    <motion.div
      key={routeKey}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{
        duration: 0.28,
        ease: MOTION_EASE_OUT_EXPO,
      }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

