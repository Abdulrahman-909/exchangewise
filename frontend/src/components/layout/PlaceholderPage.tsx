
import { useOutletContext } from 'react-router-dom'

import { LayoutDashboard } from 'lucide-react'


interface LayoutContext {

  darkMode: boolean

  pageTitle: string

}


export default function PlaceholderPage() {

  const { darkMode, pageTitle } =
    useOutletContext<LayoutContext>()


  return (

    <div
      className={`
        rounded-2xl border p-8
        ${
          darkMode
            ? 'border-slate-700 bg-slate-900'
            : 'border-slate-200 bg-white'
        }
      `}
    >

      <div className="flex min-h-80 flex-col items-center justify-center gap-4">

        <LayoutDashboard
          size={48}
          className="text-primary"
        />

        <h2 className="text-2xl font-bold">

          {pageTitle}

        </h2>

        <p
          className={
            darkMode
              ? 'text-slate-400'
              : 'text-slate-500'
          }
        >

          این بخش در حال توسعه است.

        </p>

      </div>

    </div>

  )

}
