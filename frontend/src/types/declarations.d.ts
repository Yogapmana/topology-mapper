declare module "cytoscape-svg" {
  import type { Ext } from "cytoscape";
  const ext: Ext;
  export default ext;
}

declare module "*.css" {
  const content: string;
  export default content;
}
