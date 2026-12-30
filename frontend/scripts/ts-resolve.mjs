/** Lets `node --test` run TypeScript files whose imports have no extension (npm run test:office). */
import { registerHooks } from "node:module";

registerHooks({
  resolve(name, context, next) {
    if (/^\.\.?\//.test(name) && !/\.\w+$/.test(name)) {
      try {
        return next(`${name}.ts`, context);
      } catch {
        /* the normal rule applies */
      }
    }
    return next(name, context);
  },
});
