# Providers

| Provider | Live in this harness | Prefer for | Authentication | Execution notes |
|---|---|---|---|---|
| OpenAI Images | Generation only | General generation, mask editing, multi-image inputs | `OPENAI_API_KEY` | Treat paid POST acceptance as non-repeatable when ambiguous |
| Vertex Imagen | No | IAM, region, SynthID, enterprise RAI | ADC/OAuth/service account | Needs a project and location |
| BFL FLUX | No | FLUX models, photorealism, controls, references | `BFL_API_KEY` | Preserve original async job ID and collect short-lived results promptly |
| Recraft | No | SVG/vector, logos, icons, illustration, mockups | `RECRAFT_API_KEY` | Raster and vector use different endpoints |

Default to OpenAI. Use the other providers only when the user names them, and say they can be bound and estimated but not run yet. `provider.requirements` and `pricing.snapshot` are optional previews. Options go to the provider unchanged, and the provider decides what it accepts. Ideogram remains a later typography-specialist candidate, not a v0.1.0 provider.