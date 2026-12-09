import type { NextConfig } from "next";

// Ship the sqlite artifact and pre-warmed explanations with every server function on Vercel.
const config: NextConfig = { outputFileTracingIncludes: { "/**": ["./data/ghost.sqlite", "./data/explanations/**"] } };

export default config;
