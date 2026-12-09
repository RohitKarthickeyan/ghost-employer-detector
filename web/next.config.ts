import type { NextConfig } from "next";

// Ship the sqlite artifact with every server function on Vercel.
const config: NextConfig = { outputFileTracingIncludes: { "/**": ["./data/ghost.sqlite"] } };

export default config;
