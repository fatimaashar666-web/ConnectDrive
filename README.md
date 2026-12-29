# ConnectDrive Frontend

This is the ConnectDrive dashboard and marketing site, built with Next.js 16 App Router, React 19, and TypeScript. Route pages are in `src/app`; shared UI and dashboard components are in `src/components`; API service modules are in `src/services`.

## Getting Started

From the `frontend` directory, install dependencies and start the development server:

```bash
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) with your browser to see the result.

The frontend calls the backend using `NEXT_PUBLIC_API_URL`. Copy `.env.example` to `.env.local` and keep the value aligned with the backend URL, for example `http://localhost:8000/api/v1`. The in-app SDK configuration variables in the example are used by the SDK integration screens.

The dashboard uses Axios for API calls, TanStack React Query for server state, React Hook Form and Zod for forms, and Tailwind CSS 4 for styling.

## Useful scripts

- `npm run dev` starts the development server.
- `npm run build` creates a production build.
- `npm run start` serves the production build.
- `npm run lint` runs ESLint.

## Deploy on Vercel

The easiest way to deploy your Next.js app is to use the [Vercel Platform](https://vercel.com/new?utm_medium=default-template&filter=next.js&utm_source=create-next-app&utm_campaign=create-next-app-readme) from the creators of Next.js.

Check out our [Next.js deployment documentation](https://nextjs.org/docs/app/building-your-application/deploying) for more details.
