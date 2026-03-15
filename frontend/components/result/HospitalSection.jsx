'use client'

import { useState, useCallback } from 'react'
import { useSession } from 'next-auth/react'
import {
  MapPin, Building2,
  RefreshCw, AlertCircle, Navigation, ExternalLink,
  ChevronDown, ChevronUp, Stethoscope,
} from 'lucide-react'

import StatusPlaceholder from './StatusPlaceholder'
import { getPosition } from '@/lib/utils/getPosition'
import { Button } from '@/components/ui/button'


import { searchNearbyHospitals } from '@/services/operations/hospitalAPI'

export default function HospitalSection({
  condition,
  radiusM = 5000,
  limit = 3,
}) {
  const { data: session } = useSession()

  const [hospitals, setHospitals] = useState(null)
  const [status, setStatus] = useState('idle')     // 'idle' | 'locating' | 'fetching' | 'done' | 'geo-denied' | 'error'
  const [errorMsg, setErrorMsg] = useState(null)
  const [coords, setCoords] = useState(null)
  const [expandedId, setExpandedId] = useState(null)


  const fetchHospitals = useCallback(async () => {
    if (!condition) return
    setStatus('locating')
    setErrorMsg(null)

    // Geolocation
    let position = coords
    if (!position) {
      position = await getPosition()

      if (!position) {
        setStatus('geo-denied')
        return
      }

      setCoords(position)
    }

    // Backend request
    setStatus('fetching')

    try {
      const token = session?.backendAccessToken ?? null
      const data = await searchNearbyHospitals(
        condition,
        position.lat,
        position.lon,
        token,
        radiusM,
        limit,
      )()
      setHospitals(data?.hospitals ?? [])
      setStatus('done')
    } catch (err) {
      setStatus('error')
      setErrorMsg(err.message || 'Could not fetch nearby hospitals.')
    }
  }, [condition, coords, radiusM, limit, session])

  // ── Render states ───────────────────────────────────────────────────────
  return (
    <div className="rounded-2xl border border-neutral-200/60 dark:border-neutral-800/60 bg-white dark:bg-neutral-900 shadow-sm overflow-hidden">
      <div className="flex items-center justify-between px-5 py-4 border-b border-neutral-100 dark:border-neutral-800">
        <div className="flex items-center gap-2.5">
          <div className="p-1.5 rounded-lg bg-rose-50 dark:bg-rose-950/50">
            <Stethoscope className="w-4 h-4 text-rose-600 dark:text-rose-400" />
          </div>

          <h2 className="text-sm font-semibold text-neutral-800 dark:text-neutral-200">
            Nearby Specialists
          </h2>

          {
            status === 'done' && hospitals && (
              <span className="text-xs font-medium text-neutral-400 bg-neutral-100 dark:bg-neutral-800 px-2 py-0.5 rounded-full">
                {hospitals.length} found
              </span>
            )
          }
        </div>

        {/* Retry / Refresh */}
        {(status === 'done' || status === 'error') && (
          <button
            onClick={fetchHospitals}
            title="Refresh"
            className="h-7 w-7 flex items-center justify-center rounded-lg text-neutral-400 hover:text-neutral-600 dark:hover:text-neutral-300 hover:bg-neutral-100 dark:hover:bg-neutral-800 transition-colors"
          >
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
        )}
      </div>

      {/* Body */}
      <div className="p-5">
        {
          (status === 'locating' || status === 'fetching') && (
            <StatusPlaceholder
              icon={status === 'locating' ? <Navigation className="w-5 h-5 text-sky-500 animate-pulse" /> : <Building2 className="w-5 h-5 text-sky-500 animate-pulse" />}
              text={status === 'locating' ? 'Detecting your location…' : `Finding dermatology clinics for "${condition}"…`}
            />
          )
        }

        {/* Geo denied */}
        {
          status === 'geo-denied' && (
            <div className="space-y-4">
              <StatusPlaceholder
                icon={<MapPin className="w-5 h-5 text-sky-500" />}
                text="Location permission is required to find nearby hospitals."
                sub="Please allow location access in your browser, then retry."
              />

              <Button
                variant="outline"
                size="sm"
                onClick={fetchHospitals}
                className="w-full rounded-xl h-10 text-sm"
              >
                <RefreshCw className="w-3.5 h-3.5 mr-2" />
                Retry
              </Button>
            </div>
          )
        }

        {/* Idle / not started */}
        {
          status === 'idle' && (
            <div className="space-y-3">
              <StatusPlaceholder
                icon={<MapPin className="w-5 h-5 text-sky-400" />}
                text="Find hospitals near you"
                sub="We'll use your location to find specialists for this condition."
              />

              <Button
                onClick={fetchHospitals}
                size="sm"
                className="w-full rounded-lg h-10 text-sm bg-sky-800 hover:bg-sky-700 text-white"
              >
                <Navigation className="w-3.5 h-3.5 mr-2" />
                Find Nearby Hospitals
              </Button>
            </div>
          )
        }

        {/* Error */}
        {
          status === 'error' && (
            <div className="space-y-3">
              <div className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 dark:border-red-900/50 dark:bg-red-950/30 p-3 text-sm text-red-700 dark:text-red-400">
                <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
                <span>{errorMsg}</span>
              </div>

              <Button
                variant="outline"
                size="sm"
                onClick={fetchHospitals}
                className="w-full rounded-xl h-10 text-sm"
              >
                <RefreshCw className="w-3.5 h-3.5 mr-2" />
                Try Again
              </Button>
            </div>
          )
        }

        {/* Results */}
        {
          status === 'done' && hospitals && (
            hospitals.length === 0 ? (
              <StatusPlaceholder
                icon={<Building2 className="w-5 h-5 text-neutral-300" />}
                text="No hospitals found nearby"
                sub={`Try increasing the search radius. Showing results within ${(radiusM / 1000).toFixed(0)} km.`}
              />
            ) : (
              <div className="space-y-3">
                {/* Radius note */}
                <p className="text-xs text-neutral-400 flex items-center gap-1.5">
                  <MapPin className="w-3 h-3" />
                  Within {(radiusM / 1000).toFixed(0)} km · sorted by distance
                </p>

                <div className="space-y-2.5">
                  {
                    hospitals.map((h, i) => (
                      <HospitalCard
                        key={h.osm_id ?? i}
                        hospital={h}
                        rank={i + 1}
                        expanded={expandedId === (h.osm_id ?? i)}
                        onToggle={() =>
                          setExpandedId((prev) => (prev === (h.osm_id ?? i) ? null : (h.osm_id ?? i)))
                        }
                      />
                    ))
                  }
                </div>
              </div>
            )
          )
        }
      </div>
    </div>
  )
}

function HospitalCard({ hospital, rank, expanded, onToggle }) {
  const {
    name, amenity, speciality,
    distance_km, maps_url, osm_url,
  } = hospital

  return (
    <div className="rounded-xl border border-neutral-200/70 dark:border-neutral-800/70 overflow-hidden transition-shadow duration-200 hover:shadow-md">
      {/* Card header — always visible */}
      <button
        type="button"
        onClick={onToggle}
        className="w-full text-left flex items-start gap-3 p-3.5 bg-neutral-50/60 dark:bg-neutral-800/30 hover:bg-neutral-100/80 dark:hover:bg-neutral-800/60 transition-colors duration-150"
      >
        {/* Rank circle */}
        <span className="shrink-0 w-7 h-7 mt-0.5 rounded-full bg-blue-100 dark:bg-blue-950/40 text-blue-600 dark:text-blue-400 text-xs font-bold flex items-center justify-center">
          {rank}
        </span>

        <div className="flex-1 min-w-0">
          <p className="font-semibold text-sm text-neutral-800 dark:text-neutral-200 truncate">
            {name}
          </p>

          <div className="flex items-center gap-2 mt-0.5 flex-wrap">
            {
              amenity && (
                <span className="text-[11px] font-medium px-1.5 py-0.5 rounded bg-sky-100 dark:bg-sky-950/40 text-sky-700 dark:text-sky-400 capitalize">
                  {amenity}
                </span>
              )
            }

            {
              speciality && (
                <span className="text-[11px] font-medium px-1.5 py-0.5 rounded bg-violet-100 dark:bg-violet-950/40 text-violet-700 dark:text-violet-400 capitalize">
                  {speciality}
                </span>
              )
            }

            <span className="text-[11px] text-neutral-400 flex items-center gap-0.5">
              <MapPin className="w-2.5 h-2.5" />
              {distance_km.toFixed(2)} km
            </span>
          </div>
        </div>

        {
          expanded
            ? <ChevronUp className="w-4 h-4 text-neutral-400 shrink-0 mt-0.5" />
            : <ChevronDown className="w-4 h-4 text-neutral-400 shrink-0 mt-0.5" />
        }
      </button>

      {
        expanded && (
          <div className="border-t border-neutral-200/60 dark:border-neutral-800/60 p-3.5 space-y-2.5 animate-in slide-in-from-top-1 duration-150">
            <div className="flex gap-2 pt-1">
              {
                maps_url && (
                  <a
                    href={maps_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex-1 flex items-center justify-center gap-1.5 text-xs font-medium h-8 rounded-lg bg-sky-600 hover:bg-sky-700 text-white transition-colors"
                  >
                    <Navigation className="w-3 h-3" />
                    Directions
                  </a>
                )
              }

              {
                osm_url && (
                  <a
                    href={osm_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center justify-center gap-1.5 text-xs font-medium h-8 px-3 rounded-lg border border-neutral-200 dark:border-neutral-700 text-neutral-600 dark:text-neutral-400 hover:bg-neutral-100 dark:hover:bg-neutral-800 transition-colors"
                  >
                    <ExternalLink className="w-3 h-3" />
                    OSM
                  </a>
                )
              }
            </div>
          </div>
        )
      }
    </div>
  )
}