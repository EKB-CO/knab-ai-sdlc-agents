// Is a folder with a name such as `coverage` or `target` build output, or a part of the business?

const PROJECT = /^(?:package\.json|pom\.xml|build\.gradle(?:\.kts)?|angular\.json|.+\.(?:cs|fs|vb)proj)$/

/**
 * Below `src` it is business code (src/coverage of an insurer), unless a project file next to it says that a tool
 * writes there. `root` is where the walk started, `dir` the folder being read relative to it, `names` what it holds.
 */
export function isBusinessFolder(root, dir, names) {
  const below = /(?:^|[\\/])src(?:[\\/]|$)/.test(dir) || /[\\/]src(?:[\\/](?:main|test|integrationTest))?$/.test(root)
  return below && !names.some((name) => PROJECT.test(name))
}
