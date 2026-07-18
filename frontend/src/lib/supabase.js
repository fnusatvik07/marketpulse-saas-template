import { createClient } from '@supabase/supabase-js'

// Public values — safe in the browser. RLS + the backend enforce real security.
const url = import.meta.env.VITE_SUPABASE_URL
const anon = import.meta.env.VITE_SUPABASE_ANON_KEY

export const supabase = createClient(url, anon)
