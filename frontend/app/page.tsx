"use client";

import Link from "next/link";
import Image from "next/image";
import { ArrowRight, ScanLine, Activity, MapPin, BrainCircuit, ShieldCheck, Stethoscope, FlaskConical } from "lucide-react";

import heroImage from "@/public/hero-image.svg"

export default function HomePage() {
  return (
    <div className="relative overflow-hidden bg-neutral-50 text-neutral-900 dark:bg-neutral-950 dark:text-neutral-50 transition-colors duration-500">
      <main className="relative z-10 mx-auto px-6 py-28 space-y-24">

        {/* --- Hero Section --- */}
        <section className="flex flex-col place-self-center lg:flex-row items-center gap-10">

          <div className="">
            <Image alt="hero-image" src={heroImage} />
          </div>

          {/* Hero Text */}
          <div className="w-full max-w-3xl flex flex-col gap-5 animate-in slide-in-from-bottom-8 duration-700">
            <div className="w-fit inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-blue-100 dark:bg-blue-500/10 text-blue-700 dark:text-blue-400 font-medium text-sm border border-blue-200 dark:border-blue-500/20">
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-blue-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2 w-2 bg-blue-500"></span>
              </span>
              AI-Powered Early Detection
            </div>

            <div className="flex flex-col text-5xl lg:text-7xl font-extrabold tracking-wide leading-[1.1]">
              <span>Intelligent Skin</span>
              <span className="text-transparent bg-clip-text bg-linear-to-r from-blue-600 to-cyan-500 dark:from-cyan-400 dark:to-blue-600">
                Disease Classifier
              </span>
            </div>

            <p className="text-md font-sans text-neutral-700 dark:text-neutral-500 tracking-wide">
              An AI-powered diagnostic system that automatically classifies skin conditions from uploaded images and connects you with the right healthcare professionals for timely diagnosis.
            </p>

            <div className="flex flex-col sm:flex-row gap-4 pt-4">
              <Link href="/analyze" className="group relative inline-flex items-center justify-center px-8 py-4 font-bold text-white bg-blue-600 dark:bg-cyan-500 dark:text-neutral-950 rounded-full overflow-hidden transition-all hover:scale-105 shadow-lg dark:hover:shadow-[0_0_20px_rgba(6,182,212,0.5)]">
                <span className="absolute inset-0 w-full h-full bg-linear-to-br from-blue-600 to-cyan-500 opacity-0 group-hover:opacity-100 transition-opacity"></span>
                <ScanLine className="relative mr-2 h-5 w-5" />
                <span className="relative">Start Diagnosis</span>
              </Link>
              <Link href="/about" className="inline-flex items-center justify-center px-8 py-4 font-bold text-neutral-700 dark:text-neutral-300 bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 rounded-full hover:bg-neutral-100 dark:hover:bg-neutral-800 transition-all">
                View Architecture
              </Link>
            </div>
          </div>

        </section>

        {/* --- Project Details: Bento Grid --- */}
        <section className="flex flex-col gap-20 animate-in slide-in-from-bottom-12 duration-1000 delay-300">
          <div className="flex flex-col items-center gap-5 place-self-center">
            <div className="flex gap-1 text-4xl lg:text-6xl font-black tracking-wide">
              <span>System</span>
              <span className="text-transparent bg-clip-text bg-linear-to-r from-blue-600 to-cyan-500 dark:from-cyan-400 dark:to-blue-600">
                Capabilities
              </span>
            </div>
            <p className="text-center text-neutral-600 dark:text-neutral-400 max-w-2xl mx-auto">
              Combining Deep Learning architecture with geographical routing to bridge the gap between AI diagnosis and human healthcare.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">

            {/* Bento Item 1: Detection */}
            <div className="md:col-span-2 group relative overflow-hidden bg-white dark:bg-blue-950/20 border border-neutral-200 dark:border-neutral-800 rounded-3xl p-8 hover:shadow-xl transition-all">
              <div className="absolute top-0 right-0 p-8 opacity-10 group-hover:opacity-20 transition-opacity">
                <Stethoscope className="h-32 w-32 text-blue-500 dark:text-cyan-400" />
              </div>
              <div className="relative z-10 space-y-4">
                <div className="h-12 w-12 rounded-full bg-blue-100 dark:bg-blue-500/20 flex items-center justify-center mb-6">
                  <BrainCircuit className="h-6 w-6 text-blue-600 dark:text-blue-400" />
                </div>
                <h3 className="text-2xl font-bold text-neutral-900 dark:text-white">Multi-Class Disease Classification</h3>
                <p className="text-neutral-600 dark:text-neutral-400 max-w-md">
                  Automatically classifies uploaded skin images into specific disease categories, such as Acne, Rosacea, Basal Cell Carcinoma, and Melanoma.
                </p>
              </div>
            </div>

            {/* Bento Item 2: Feedback */}
            <div className="group relative overflow-hidden bg-white dark:bg-amber-900/20 border border-neutral-200 dark:border-neutral-800 rounded-3xl p-8 hover:shadow-xl transition-all">
              <div className="space-y-4">
                <div className="h-12 w-12 rounded-full bg-amber-100 dark:bg-amber-500/20 flex items-center justify-center mb-6">
                  <ShieldCheck className="h-6 w-6 text-amber-600 dark:text-amber-400" />
                </div>
                <h3 className="text-xl font-bold text-neutral-900 dark:text-white">Continuous Feedback</h3>
                <p className="text-neutral-600 dark:text-neutral-400 text-sm">
                  Users can provide feedback on the system's accuracy, allowing the dataset and model to improve over time.
                </p>
              </div>
            </div>

            {/* Bento Item 3: Hospital Routing */}
            <div className="group relative overflow-hidden bg-neutral-900 dark:bg-pink-950/20 border border-neutral-800 rounded-3xl p-8 hover:shadow-xl transition-all">
              <div className="relative z-10 space-y-4">
                <div className="h-12 w-12 rounded-full bg-pink-500/20 flex items-center justify-center mb-6">
                  <MapPin className="h-6 w-6 text-pink-400" />
                </div>
                <h3 className="text-xl font-bold text-white">Healthcare Recommendation</h3>
                <p className="text-neutral-400 text-sm">
                  Based on the detected disease, the system suggests relevant hospitals and clinics for further diagnosis and treatment.
                </p>
              </div>
            </div>

            {/* Bento Item 4: Architecture */}
            <div className="md:col-span-2 group relative overflow-hidden bg-white dark:bg-emerald-500/10 border border-neutral-200 dark:border-neutral-800 rounded-3xl p-8 hover:shadow-xl transition-all">
              <div className="flex flex-col md:flex-row gap-8 items-center">
                <div className="flex-1 space-y-4">
                  <div className="h-12 w-12 rounded-full bg-emerald-100 dark:bg-emerald-500/20 flex items-center justify-center mb-6">
                    <FlaskConical className="h-6 w-6 text-emerald-600 dark:text-emerald-400" />
                  </div>
                  <h3 className="text-2xl font-bold text-neutral-900 dark:text-white">Robust CNN Architecture</h3>
                  <p className="text-neutral-600 dark:text-neutral-400">
                    Trained utilizing advanced techniques including Batch Normalization for improved convergence and the Adam Optimizer for efficient, adaptive learning.
                  </p>
                </div>
                <div className="flex-1 w-full flex flex-col gap-3">
                  {/* Tech Stack Pills */}
                  <div className="bg-neutral-50 dark:bg-neutral-950/50 border border-neutral-200 dark:border-neutral-800 p-3 rounded-lg flex justify-between items-center">
                    <span className="font-mono text-sm font-semibold">Frontend</span>
                    <span className="text-sm text-neutral-500">Next.js & React</span>
                  </div>
                  <div className="bg-neutral-50 dark:bg-neutral-950/50 border border-neutral-200 dark:border-neutral-800 p-3 rounded-lg flex justify-between items-center">
                    <span className="font-mono text-sm font-semibold">Backend API</span>
                    <span className="text-sm text-neutral-500">FastAPI (Python)</span>
                  </div>
                  <div className="bg-neutral-50 dark:bg-neutral-950/50 border border-neutral-200 dark:border-neutral-800 p-3 rounded-lg flex justify-between items-center">
                    <span className="font-mono text-sm font-semibold">Deep Learning</span>
                    <span className="text-sm text-neutral-500">TensorFlow/Keras</span>
                  </div>
                </div>
              </div>
            </div>

          </div>
        </section>

      </main>

      {/* Required CSS for the Scanner Animation */}
      <style dangerouslySetInnerHTML={{
        __html: `
        @keyframes scan {
          0%, 100% { transform: tranneutralY(0); opacity: 0; }
          10%, 90% { opacity: 1; }
          50% { transform: tranneutralY(300px); }
        }
      `}} />
    </div>
  );
}