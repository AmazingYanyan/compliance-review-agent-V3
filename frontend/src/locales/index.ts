import { createI18n } from 'vue-i18n'
import zh from './langs/zh.json'

const i18n = createI18n({
  locale: 'zh',
  legacy: false,
  globalInjection: true,
  messages: { zh }
})

export const $t = (key: string): string => i18n.global.t(key)

export default i18n
