import { toRaw, type InjectionKey } from 'vue'
import type { ChecklistNode, ReviewChecklist } from '@/api/system-configuration'

export const checklistExpansionKey: InjectionKey<{
  expanded: Set<number>
  collapsed: Set<number>
}> = Symbol('checklist expansion')

const keys = new WeakMap<ChecklistNode, number>()
let nextKey = 1

export function nodeKey(node: ChecklistNode) {
  const raw = toRaw(node)
  let key = keys.get(raw)
  if (key === undefined) {
    key = nextKey++
    keys.set(raw, key)
  }
  return key
}

export function replaceNode(previous: ChecklistNode, replacement: ChecklistNode) {
  keys.set(replacement, nodeKey(previous))
  return replacement
}

export function childrenOf(node: ChecklistNode) {
  return 'children' in node ? node.children : []
}

export function updateSiblings(
  nodes: ChecklistNode[],
  parentKeys: number[],
  update: (siblings: ChecklistNode[]) => ChecklistNode[]
): ChecklistNode[] {
  if (!parentKeys.length) return update(nodes)
  const [parent, ...rest] = parentKeys
  return nodes.map((node) => {
    if (nodeKey(node) !== parent || !('children' in node)) return node
    return replaceNode(node, { ...node, children: updateSiblings(node.children, rest, update) })
  })
}

export function countNodes(nodes: ChecklistNode[]): number {
  return nodes.reduce((total, node) => total + 1 + countNodes(childrenOf(node)), 0)
}

export function licenseChoices(list?: ReviewChecklist) {
  const choices = new Map<string, string>()
  for (const business of list?.businesses ?? []) {
    for (const subject of childrenOf(business)) {
      if (!childrenOf(subject).some((material) => material.name.trim() === '营业执照')) continue
      const path = [business.name.trim(), subject.name.trim()]
      choices.set(JSON.stringify(path), path.join(' / '))
    }
  }
  return choices
}
