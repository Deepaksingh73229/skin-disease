'use client'

import { useState } from 'react'
import { useSession } from 'next-auth/react'
import { Star, Send, CheckCircle2, MessageSquare, ThumbsUp, ThumbsDown } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import AccuracyBtn from './AccuracyBtn'
import { submitFeedback } from '@/services/operations/feedbackAPI'


export default function FeedbackSection({ condition, confidence = null, onSubmitted }) {
  const { data: session } = useSession()

  const [accuracy, setAccuracy] = useState(null)
  const [rating, setRating] = useState(0)
  const [hoverRating, setHoverRating] = useState(0)
  const [comment, setComment] = useState('')
  const [status, setStatus] = useState('idle')
  const [errorMsg, setErrorMsg] = useState(null)

  const canSubmit = (accuracy !== null || rating > 0) && status === 'idle'

  const RATING_LABELS = {
    1: 'Poor',
    2: 'Fair',
    3: 'Good',
    4: 'Very good',
    5: 'Excellent',
  }

  const handleSubmit = async () => {
    if (!canSubmit) return

    setStatus('submitting')
    setErrorMsg(null)

    const payload = {
      condition,
      accuracyVote: accuracy,
      rating: rating > 0 ? rating : null,
      comment: comment.trim() || null,
      confidence,
    }

    try {
      const accessToken = session?.backendAccessToken ?? null
      const response = await submitFeedback(payload, accessToken)()
      setStatus('done')
      onSubmitted?.(response)
    } catch (err) {
      setStatus('error')
      setErrorMsg(err?.message || 'Could not submit feedback. Please try again.')
    }
  }

  // Thank You Message
  if (status === 'done') {
    return (
      <div className="rounded-2xl border border-neutral-200/60 dark:border-neutral-800/60 bg-white dark:bg-neutral-900 shadow-sm overflow-hidden">
        <div className="flex flex-col items-center gap-3 py-10 px-5 text-center animate-in fade-in zoom-in-95 duration-300">
          <div className="w-12 h-12 rounded-full bg-emerald-50 dark:bg-emerald-950/30 flex items-center justify-center">
            <CheckCircle2 className="w-6 h-6 text-emerald-600 dark:text-emerald-400" />
          </div>

          <div>
            <p className="font-semibold text-neutral-800 dark:text-neutral-200">
              Thank you for your feedback
            </p>
            <p className="text-sm text-neutral-500 mt-1">
              Your input helps improve our AI model.
            </p>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="rounded-2xl border border-sky-200/30 dark:border-sky-800/30 bg-white dark:bg-neutral-900 shadow-sm overflow-hidden">

      {/* Header */}
      <div className="flex items-center gap-2.5 px-5 py-3 border-b border-neutral-100 dark:border-neutral-800">
        <div className="p-1 rounded-full bg-violet-50 dark:bg-violet-950/50 place-self-center">
          <MessageSquare className="scale-75 text-cyan-600 dark:text-cyan-400" />
        </div>

        <h2 className="font-extrabold text-neutral-700 dark:text-neutral-300">
          Rate This Diagnosis
        </h2>

        <span className="ml-auto text-xs text-neutral-400">Optional</span>
      </div>

      <div className="p-5 space-y-5">
        <div className="flex flex-col gap-2">
          <p className="text-xs font-semibold uppercase tracking-widest text-neutral-600 dark:text-neutral-400">
            Was the diagnosis accurate?
          </p>

          <div className="flex gap-3">
            <AccuracyBtn
              active={accuracy === 'correct'}
              onClick={() => setAccuracy(accuracy === 'correct' ? null : 'correct')}
              variant="positive"
            >
              <ThumbsUp className="w-4 h-4" />
              <span>Yes, correct</span>
            </AccuracyBtn>

            <AccuracyBtn
              active={accuracy === 'incorrect'}
              onClick={() => setAccuracy(accuracy === 'incorrect' ? null : 'incorrect')}
              variant="negative"
            >
              <ThumbsDown className="w-4 h-4" />
              No, incorrect
            </AccuracyBtn>
          </div>
        </div>

        {/* Star Ratings */}
        <div className="space-y-2">
          <p className="text-xs font-semibold uppercase tracking-widest text-neutral-600 dark:text-neutral-400">
            Overall experience
          </p>

          <div
            className="flex gap-1.5"
            onMouseLeave={() => setHoverRating(0)}
            role="group"
            aria-label="Star rating"
          >
            {[1, 2, 3, 4, 5].map((n) => {
              const filled = n <= (hoverRating || rating)
              return (
                <button
                  key={n}
                  type="button"
                  aria-label={`${n} star${n > 1 ? 's' : ''}`}
                  onClick={() => setRating(rating === n ? 0 : n)}
                  onMouseEnter={() => setHoverRating(n)}
                  className="p-0.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400 rounded"
                >
                  <Star
                    className={[
                      'w-5 h-5 transition-all duration-100',
                      filled
                        ? 'fill-amber-400/50 text-amber-400/60 scale-110'
                        : 'fill-transparent text-neutral-300 dark:text-neutral-700 hover:text-amber-300',
                    ].join(' ')}
                  />
                </button>
              )
            })}

            {
              rating > 0 && (
                <span className="ml-2 self-center text-sm text-neutral-500">
                  {RATING_LABELS[rating]}
                </span>
              )
            }
          </div>
        </div>

        {/* Comment Section */}
        <div className="space-y-2">
          <p className="text-xs font-semibold uppercase tracking-widest text-neutral-600 dark:text-neutral-400">
            Additional comments
          </p>

          <Textarea
            placeholder="Tell us more — what was right, what was wrong, or anything that could help improve the model…"
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            rows={3}
            maxLength={500}
            className="resize-none text-sm rounded-xl border-neutral-200 dark:border-neutral-800 bg-neutral-50 dark:bg-neutral-800/50 focus:ring-1 focus:ring-sky-500/50 placeholder:text-neutral-400 dark:placeholder:text-neutral-500"
          />

          <div className="text-right text-xs text-neutral-400 tabular-nums">
            {comment.length}/500
          </div>
        </div>

        {/* Error Message */}
        {
          status === 'error' && errorMsg && (
            <p role="alert" className="text-sm text-red-600 dark:text-red-400">
              {errorMsg}
            </p>
          )
        }

        {/* Submit Feedback */}
        <Button
          type="button"
          onClick={handleSubmit}
          disabled={!canSubmit || status === 'submitting'}
          className="w-full h-11 rounded-xl bg-cyan-700 dark:bg-cyan-500 hover:bg-cyan-600 hover:dark:bg-cyan-400 dark:text-neutral-900  text-white text-sm font-medium shadow-sm disabled:opacity-50 transition-all duration-150 active:scale-[0.98] cursor-pointer"
        >
          {
            status === 'submitting' ? (
              <span className="flex items-center gap-2">
                <span className="w-4 h-4 rounded-full border-2 border-white/30 border-t-white animate-spin" />
                Submitting…
              </span>
            ) : (
              <span className="flex items-center gap-2">
                <Send className="w-4 h-4" />
                Submit Feedback
              </span>
            )
          }
        </Button>
      </div>
    </div>
  )
}