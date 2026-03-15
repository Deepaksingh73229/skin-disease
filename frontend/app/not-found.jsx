import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Activity, Microscope, Terminal, ArrowLeft, Loader2 } from "lucide-react";

export default function NotFound() {
  return (
    <div className="flex items-center justify-center pt-28 font-sans text-slate-900">
      <div className="max-w-5xl w-full grid md:grid-cols-2 gap-10 items-center">
        {/* Left Side: The "AI Diagnostic Log" (Creative Element) */}
        <div className="bg-neutral-950 rounded-xl p-6 shadow-2xl border border-slate-800 font-mono text-sm relative overflow-hidden">
          {/* Decorative Top Bar */}
          <div className="flex items-center gap-2 mb-4 pb-4 border-b border-slate-800">
            <div className="h-3 w-3 rounded-full bg-red-500"></div>
            <div className="h-3 w-3 rounded-full bg-amber-500"></div>
            <div className="h-3 w-3 rounded-full bg-green-500"></div>
            <span className="ml-2 text-slate-500 text-xs">system_diagnostics.exe</span>
          </div>

          {/* Animated Log Sequence */}
          <div className="space-y-3 text-slate-300">
            <p className="flex items-center gap-2">
              <span className="text-blue-500">{">"}</span> Initialize route_scan...
            </p>

            <p className="flex items-center gap-2 animate-pulse">
              <span className="text-blue-500">{">"}</span> Analyzing neural pathways...
            </p>

            <p className="flex items-center gap-2 text-red-400">
              <span className="text-red-500">{">"}</span> Error 404: Endpoint missing.
            </p>

            <p className="flex gap-2">
              <span className="text-amber-500">{">"}</span>
              <span>Warning: This module is currently residing in the developer's local environment.</span>
            </p>

            <p className="flex items-center gap-2 pt-4 text-green-400">
              <Loader2 className="h-4 w-4 animate-spin" />
              Compiling new UI components...
            </p>
          </div>
        </div>

        {/* Right Side: The Friendly Message */}
        <div className="space-y-6 text-center md:text-left">
          <div className="inline-flex items-center justify-center p-3 bg-blue-100 rounded-full mb-2">
            <Microscope className="h-8 w-8 text-blue-600" />
          </div>

          <h1 className="text-4xl font-extrabold tracking-tight text-neutral-700 dark:text-neutral-500">
            Diagnosis: <br />
            <span className="text-blue-600">Page Not Found</span>
          </h1>

          <p className="text-lg text-slate-600 leading-relaxed">
            It looks like you've navigated to a section of our system that is currently under clinical trials.
          </p>

          <div className="bg-white border border-slate-200 rounded-lg p-4 shadow-sm">
            <h3 className="font-semibold flex items-center gap-2 text-slate-800 mb-1">
              <Activity className="h-4 w-4 text-amber-500" />
              Developer Status: Active
            </h3>

            <p className="text-sm text-slate-500">
              Our lead engineer is actively writing code and training models for this module. Please check back later!
            </p>
          </div>

          <div className="">
            <Link href="/">
              <Button size="lg" className="w-full sm:w-auto bg-blue-600 hover:bg-blue-700 text-neutral-200">
                <ArrowLeft className="mr-2 h-4 w-4" />
                Return to Dashboard
              </Button>
            </Link>
          </div>
        </div>

      </div>
    </div>
  );
}