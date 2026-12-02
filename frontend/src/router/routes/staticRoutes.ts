import { AppRouteRecordRaw } from '@/utils/router'
import { AppRouteRecord } from '@/types/router'

/**
 * 静态路由配置
 *
 * 本轮采用「静态受保护路由」：不再依赖上游的动态菜单 / 权限接口。
 * - `/auth/login`、`/auth/register`：匿名可访问；
 * - `/dashboard`：受保护，未登录时由路由守卫跳转到登录页。
 *
 * `/dashboard` 采用上游 ADP 的嵌套结构：父路由承载布局（`@views/index/index.vue`），
 * 子路由承载工作台内容页，布局的 `ArtPageContent` 通过 `RouterView` 渲染子级。
 */
export const DASHBOARD_PATH = '/dashboard'

/** 「我的任务」路由前缀 */
export const TASK_PATH = '/tasks'

const TASK_CREATE_PATH = `${TASK_PATH}/new`
const REVIEW_WORKBENCH_PATH = '/review-workbench'
export const SYSTEM_CONFIGURATION_PATH = '/system/configuration'

export const staticRoutes: AppRouteRecordRaw[] = [
  {
    path: '/auth/login',
    name: 'Login',
    component: () => import('@views/auth/login/index.vue'),
    meta: { title: 'menus.login.title', isHideTab: true }
  },
  {
    path: '/auth/register',
    name: 'Register',
    component: () => import('@views/auth/register/index.vue'),
    meta: { title: 'menus.register.title', isHideTab: true }
  },
  {
    path: DASHBOARD_PATH,
    name: 'Dashboard',
    component: () => import('@views/index/index.vue'),
    meta: { title: 'menus.dashboard.title', icon: 'ri:pie-chart-line' },
    children: [
      {
        path: '',
        name: 'DashboardWorkbench',
        component: () => import('@views/dashboard/index.vue'),
        meta: {
          title: 'menus.dashboard.title',
          icon: 'ri:pie-chart-line',
          keepAlive: true,
          fixedTab: true
        }
      }
    ]
  },
  {
    path: TASK_PATH,
    name: 'Tasks',
    component: () => import('@views/index/index.vue'),
    meta: { title: 'menus.tasks.title', icon: 'ri:file-list-3-line' },
    children: [
      {
        path: '',
        name: 'TaskList',
        component: () => import('@views/tasks/list/index.vue'),
        meta: {
          title: 'menus.tasks.list.title',
          icon: 'ri:file-list-3-line'
        }
      },
      {
        path: 'new',
        name: 'TaskCreate',
        component: () => import('@views/tasks/create/index.vue'),
        meta: { title: 'menus.tasks.create.title', icon: 'ri:file-add-line' }
      },
      {
        path: ':taskId/license',
        name: 'LicenseWorkbench',
        component: () => import('@views/tasks/workbench/license.vue'),
        meta: {
          title: '营业执照核对',
          icon: 'ri:task-line',
          activePath: REVIEW_WORKBENCH_PATH,
          collapseSidebar: true
        }
      },
      {
        path: ':taskId/workbench',
        name: 'TaskWorkbench',
        component: () => import('@views/tasks/workbench/index.vue'),
        meta: {
          title: 'menus.tasks.workbench.title',
          icon: 'ri:task-line',
          activePath: REVIEW_WORKBENCH_PATH,
          collapseSidebar: true
        }
      }
    ]
  },
  {
    path: REVIEW_WORKBENCH_PATH,
    component: () => import('@views/index/index.vue'),
    children: [
      {
        path: '',
        name: 'ReviewWorkbenchEntry',
        component: () => import('@views/tasks/workbench/entry.vue'),
        meta: { title: 'menus.tasks.workbench.title', icon: 'ri:task-line' }
      }
    ]
  },
  {
    path: SYSTEM_CONFIGURATION_PATH,
    component: () => import('@views/index/index.vue'),
    children: [
      {
        path: '',
        name: 'SystemConfiguration',
        component: () => import('@views/system/configuration/index.vue'),
        meta: { title: '系统配置', icon: 'ri:settings-4-line' }
      }
    ]
  },
  {
    path: '/403',
    name: 'Exception403',
    component: () => import('@views/exception/403/index.vue'),
    meta: { title: '403', isHideTab: true }
  },
  {
    path: '/500',
    name: 'Exception500',
    component: () => import('@views/exception/500/index.vue'),
    meta: { title: '500', isHideTab: true }
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'Exception404',
    component: () => import('@views/exception/404/index.vue'),
    meta: { title: '404', isHideTab: true }
  }
]

/**
 * 本地静态菜单
 *
 * 侧栏菜单直接由本地路由提供，不接上游动态菜单 API。
 * 顺序决定侧栏排列与首页路径（`getFirstMenuPath` 取第一个可导航项）；
 * 「工作台」排在首位，保持首页路径为 `/dashboard`。
 *
 * `component` 字段是侧栏过滤菜单项的必需条件（见 `SidebarSubmenu.filterRoutes`）。
 */
export const staticMenuList: AppRouteRecord[] = [
  {
    path: DASHBOARD_PATH,
    name: 'DashboardWorkbench',
    component: '/dashboard/index',
    meta: {
      title: 'menus.dashboard.title',
      icon: 'ri:pie-chart-line'
    }
  },
  {
    path: TASK_PATH,
    name: 'TaskList',
    component: '/tasks/list/index',
    meta: {
      title: 'menus.tasks.title',
      icon: 'ri:file-list-3-line'
    }
  },
  {
    path: TASK_CREATE_PATH,
    name: 'TaskCreate',
    component: '/tasks/create/index',
    meta: { title: 'menus.tasks.create.title', icon: 'ri:file-add-line' }
  },
  {
    path: REVIEW_WORKBENCH_PATH,
    name: 'ReviewWorkbenchEntry',
    component: '/tasks/workbench/entry',
    meta: { title: 'menus.tasks.workbench.title', icon: 'ri:task-line' }
  },
  {
    path: SYSTEM_CONFIGURATION_PATH,
    name: 'SystemConfiguration',
    component: '/system/configuration/index',
    meta: { title: '系统配置', icon: 'ri:settings-4-line' }
  }
]
