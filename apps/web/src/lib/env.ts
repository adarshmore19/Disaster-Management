import { z } from "zod";

const clientEnvSchema = z.object({
  NEXT_PUBLIC_API_BASE_URL: z
    .string()
    .trim()
    .url("NEXT_PUBLIC_API_BASE_URL must be a valid HTTP(S) URL")
    .default("http://localhost:8000"),
  NEXT_PUBLIC_APP_ENV: z
    .enum(["development", "test", "staging", "production"])
    .default("development"),
  NEXT_PUBLIC_OPERATIONAL_MODE: z.enum(["simulation", "pilot"]).default("simulation"),
});

export type ClientEnv = z.infer<typeof clientEnvSchema>;

export function parseClientEnv(raw: Record<string, string | undefined>): ClientEnv {
  return clientEnvSchema.parse({
    NEXT_PUBLIC_API_BASE_URL: raw.NEXT_PUBLIC_API_BASE_URL || undefined,
    NEXT_PUBLIC_APP_ENV: raw.NEXT_PUBLIC_APP_ENV || undefined,
    NEXT_PUBLIC_OPERATIONAL_MODE: raw.NEXT_PUBLIC_OPERATIONAL_MODE || undefined,
  });
}

export const clientEnv: ClientEnv = parseClientEnv({
  NEXT_PUBLIC_API_BASE_URL: process.env.NEXT_PUBLIC_API_BASE_URL,
  NEXT_PUBLIC_APP_ENV: process.env.NEXT_PUBLIC_APP_ENV,
  NEXT_PUBLIC_OPERATIONAL_MODE: process.env.NEXT_PUBLIC_OPERATIONAL_MODE,
});

