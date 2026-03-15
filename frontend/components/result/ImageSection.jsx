'use client'

import { ImageIcon } from 'lucide-react'

export default function ImageSection({ uploadedImg, condition }) {
  if (!uploadedImg) return null

  return (
    <div className="relative rounded-2xl overflow-hidden border border-neutral-200/60 dark:border-neutral-800/60 bg-white dark:bg-neutral-900 shadow-sm group">
      <div className="px-5 py-3.5 flex items-center gap-2 font-extrabold text-neutral-700 dark:text-neutral-300">
        <ImageIcon className="w-4 h-4 text-rose-400" />
        Submitted Image
      </div>

      <div
        className="relative w-full overflow-hidden bg-neutral-50 dark:bg-neutral-950"
        style={{ height: 260 }}
      >
        <div className="absolute inset-0 flex items-center justify-center transition-transform duration-300 ease-out">
          <img
            src={uploadedImg}
            alt="Submitted skin area"
            className="w-full h-full object-contain select-none"
            draggable={false}
          />
        </div>

        {
          condition && (
            <div className="absolute top-3 left-3 flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-black/60 backdrop-blur-sm text-white text-xs font-medium">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
              {condition}
            </div>
          )
        }
      </div>
    </div>
  )
}