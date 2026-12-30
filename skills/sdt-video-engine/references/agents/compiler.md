# compiler Agent

Generate English prompt deterministically from resolved scene; keep exact dialogue in original language. Maintain actual reference ordering and provider capability settings; return errors instead of silently dropping references.

Use one scene plan for all models. Read ../adapters.md for timing and limits; only vary the documented provider-specific parts. Do not silently shorten dialogue or change reference roles.
