// =====================================================
// WEATHERLAB — MOTION SYSTEM (Framer Motion)
// Reusable variants. Import and pass to <motion.div variants={...} />.
// Timing values mirror --dur-* and --ease-out in styles/tokens.css.
// =====================================================

import { useReducedMotion } from "framer-motion";

export const EASE_OUT = [0.22, 0.8, 0.24, 1];
export const EASE_IN_OUT = [0.65, 0, 0.35, 1];

export const DURATION = {
  fast: 0.18,
  base: 0.35,
  slow: 0.7,
};

// Page-level transition: content rises and fades when the active page changes.
export const pageVariants = {
  initial: { opacity: 0, y: 14 },
  animate: {
    opacity: 1,
    y: 0,
    transition: { duration: DURATION.slow, ease: EASE_OUT },
  },
  exit: {
    opacity: 0,
    y: -8,
    transition: { duration: DURATION.fast, ease: EASE_IN_OUT },
  },
};

// Parent container that staggers its children.
export const staggerContainer = (stagger = 0.07, delayChildren = 0.05) => ({
  hidden: {},
  visible: {
    transition: {
      staggerChildren: stagger,
      delayChildren,
    },
  },
});

// Child item used inside staggerContainer.
export const riseItem = {
  hidden: { opacity: 0, y: 22, filter: "blur(8px)" },
  visible: {
    opacity: 1,
    y: 0,
    filter: "blur(0px)",
    transition: { duration: DURATION.slow, ease: EASE_OUT },
  },
};

// Simple fade for overlays and secondary content.
export const fadeIn = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { duration: DURATION.base, ease: EASE_OUT },
  },
};

// Hover and tap feedback for interactive glass cards.
// Use with whileHover={cardHover} and whileTap={cardTap}.
export const cardHover = {
  y: -6,
  transition: { duration: DURATION.base, ease: EASE_OUT },
};

export const cardTap = {
  scale: 0.985,
  transition: { duration: DURATION.fast },
};

// Small buttons and icon buttons.
export const buttonHover = {
  scale: 1.02,
  transition: { duration: DURATION.fast, ease: EASE_OUT },
};

export const buttonTap = {
  scale: 0.96,
  transition: { duration: DURATION.fast },
};

// Mobile sidebar drawer. Pair with animate="open" / "closed".
export const sidebarVariants = {
  closed: {
    x: "-105%",
    transition: { duration: DURATION.base, ease: EASE_IN_OUT },
  },
  open: {
    x: "0%",
    transition: { duration: DURATION.base, ease: EASE_OUT },
  },
};

// Backdrop behind the open mobile drawer.
export const overlayVariants = {
  closed: { opacity: 0, transition: { duration: DURATION.fast } },
  open: { opacity: 1, transition: { duration: DURATION.base } },
};

// Active navigation indicator: a shared element that slides between items.
// Use with layoutId="nav-indicator" on the indicator element.
export const navIndicatorTransition = {
  type: "spring",
  stiffness: 380,
  damping: 32,
};

// Animated number/value reveal (pair with a count-up hook for numbers).
export const valueReveal = {
  hidden: { opacity: 0, y: 6 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration: DURATION.base, ease: EASE_OUT },
  },
};

// Returns the variant set to use. When the user prefers reduced motion,
// every variant becomes an instant state change.
export function useMotionVariants(variants) {
  const reduce = useReducedMotion();

  if (!reduce) return variants;

  const instant = {};
  Object.keys(variants).forEach((key) => {
    const value = variants[key];
    instant[key] =
      typeof value === "object" && value !== null
        ? { ...value, transition: { duration: 0 } }
        : value;
  });
  return instant;
}

// Hover/tap props that disable themselves under reduced motion.
export function useInteractionProps() {
  const reduce = useReducedMotion();

  if (reduce) return {};

  return {
    whileHover: cardHover,
    whileTap: cardTap,
  };
}
