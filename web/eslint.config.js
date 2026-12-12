import js from "@eslint/js";
import globals from "globals";
import jsxA11y from "eslint-plugin-jsx-a11y";
import reactHooks from "eslint-plugin-react-hooks";
import tseslint from "typescript-eslint";

export default tseslint.config(
  {
    ignores: [
      "**/dist/**",
      "storybook-static/**",
      "playwright-report/**",
      "test-results/**",
      "**/public/sw.js",
      "apps/web/android/**",
      "e2e/{probe,r2*,r3*}.mjs" /* throwaway QA probes, not part of any suite */,
    ],
  },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  jsxA11y.flatConfigs.recommended,
  { files: ["scripts/**/*.mjs", "*.config.{js,ts}"], languageOptions: { globals: globals.node } },
  {
    files: ["**/*.cjs"],
    languageOptions: { globals: globals.node, sourceType: "commonjs" },
    rules: { "@typescript-eslint/no-require-imports": "off" },
  },
  // Browser-driving scripts also hold code that runs inside the page.
  { files: ["scripts/{mobile-check,shoot}.mjs"], languageOptions: { globals: { ...globals.node, ...globals.browser } } },
  {
    plugins: { "react-hooks": reactHooks },
    rules: {
      "react-hooks/rules-of-hooks": "error",
      "react-hooks/exhaustive-deps": "warn",
      "@typescript-eslint/no-explicit-any": "off", // API payloads are typed by the OpenAPI spec, not duplicated here
      "jsx-a11y/no-autofocus": "error",
      "jsx-a11y/label-has-associated-control": ["error", { assert: "either", depth: 3 }],
    },
  },
  // Playwright fixtures are not React: `use` is its callback and `({}, use)` is its signature.
  { files: ["e2e/**/*.ts"], rules: { "react-hooks/rules-of-hooks": "off", "no-empty-pattern": "off" } },
);
