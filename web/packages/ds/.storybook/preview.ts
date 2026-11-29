import type { Preview } from "@storybook/react-vite";
import "@fontsource/baloo-tamma-2/400.css";
import "@fontsource/baloo-tamma-2/600.css";
import "@fontsource/baloo-tamma-2/700.css";
import "../src/styles.css";

const preview: Preview = {
  parameters: {
    layout: "padded",
    backgrounds: { default: "cream", values: [{ name: "cream", value: "#FFF4EF" }] },
    viewport: { defaultViewport: "maker360" },
  },
};
export default preview;
