# React inventory (discovery)

Use `tsc`, `rg` and reading; for a slice of a few dozen files reading is enough. Record per file in `inventory.json`.

## Per file

- **Components**: name, file, props (with types if known), local state, hooks used, context consumed, children
  rendered, event handlers, conditional rendering, lists.
- **Hooks**: custom hooks and what they wrap (state, effects, fetching).
- **Routes**: path to component, nested routes, protected-route wrappers, lazy routes.
- **Stores**: slices, stores, contexts with state shape and actions.
- **API calls**: method, URL pattern, payload shape, where it is called from.
- **Dependency graph**: component to components, hooks and stores it uses.
- **Facts for rule matching** (per unit): `kinds` (see work units), `hooks` used (`useState`, `useMemo`,
  `useCallback`, `useEffect`, `useLayoutEffect`, `useRef`, `useContext`), `imports` (external packages), `features`:
  `conditionals`, `lists`, `children`, `context`, `effects`, `test-ids`, `route-wrappers`, `env`, `app-root`.

## Stack facts (once per slice)

Package manager (lockfile), workspace tool, framework and build tool (Vite, CRA, Webpack, Parcel; Next.js and Remix
flagged), language (JS, TS or mixed), routing (react-router version, TanStack Router), state (Redux, Zustand, MobX,
Jotai, context only), data fetching (fetch, axios, react-query, SWR, Apollo), forms (react-hook-form, Formik, plain),
styling (CSS, CSS Modules, Sass, styled-components, Emotion, Tailwind, MUI, Chakra, Ant Design), i18n, env vars,
existing tests.

## Frontend or backend

A dependency is a frontend capability only if client code (components and what they import) imports it. Server-side
packages that client code does not import (`express`, `pg`, `cors`, a `lodash` only the server uses) go to
`handoff.json` with their `be.*` key. Webpack loaders and plugins (`*-loader`, `*-webpack-plugin`, `webpack-*`) are
build tooling and get no capability question.

## Capabilities (npm package to key)

`react-router`, `react-router-dom` routing.client; `redux`, `@reduxjs/toolkit`, `react-redux`, `zustand`, `mobx`
state.global-store; `jotai` state.atoms; `@tanstack/react-query`, `react-query`, `swr` http.data-fetching-cache;
`axios` http.client; `react-hook-form`, `formik` forms.management; `zod`, `yup` validation.schema;
`react-datepicker` ui.date-picker; `react-select` ui.select; `react-modal` ui.modal; `react-toastify`,
`react-hot-toast` ui.toast; `recharts`, `chart.js`, `react-chartjs-2` ui.charts; `date-fns`, `dayjs`, `moment`
util.dates; `lodash` util.general; `clsx`, `classnames` util.classnames; `@mui/material`, `@chakra-ui/react`, `antd`,
`react-bootstrap` ui.component-library; `styled-components`, `@emotion/react` styling.css-in-js; `react-icons`,
`@heroicons/react`, `lucide-react` ui.icons. Anything else: `unknown:<package>`, which the decide stage must classify.
React itself and toolchain packages need no decision.

## Outputs

`inventory.json`, `inventory.md`, `handoff.json` as in `conv-workflow` `references/discovery.md`. Also write the
client-side API calls into `inventory.json` under `api_calls`: the oracle stage and the Angular API service units use them.
