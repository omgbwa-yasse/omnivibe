import "server-only";

import type * as OutletOrm from "outlet-orm";

/**
 * Loads outlet-orm with Node's real `require`.
 *
 * outlet-orm is CommonJS and re-exports its API layer with `...ApiLayer` in src/index.js.
 * Static CJS export detection cannot see spread exports, so `import { createAdapter }
 * from "outlet-orm"` resolves to undefined under Next.js; Turbopack also rewrites
 * `createRequire(import.meta.url)` into a stub that returns `{}`. Getting `module`
 * through `process.getBuiltinModule` (Node >= 22.3) bypasses both. The package is in
 * `serverExternalPackages`, so it is resolved from node_modules at runtime.
 * Types still come from the package's own .d.ts.
 */
const { createRequire } = process.getBuiltinModule("node:module");
const nodeRequire = createRequire(`${process.cwd()}/package.json`);
const outlet = nodeRequire("outlet-orm") as typeof OutletOrm;

export const {
  Api,
  ApiForbiddenError,
  ApiNotFoundError,
  ApiResponseError,
  ApiUnauthorizedError,
  ApiValidationError,
  createAdapter,
} = outlet;
