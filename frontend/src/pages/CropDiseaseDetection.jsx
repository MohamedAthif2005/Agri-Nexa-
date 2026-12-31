import { useEffect, useRef, useState } from 'react'
import {
  ArrowRight,
  Check,
  CheckCircle2,
  ChevronRight,
  CircleHelp,
  CloudUpload,
  FileImage,
  Leaf,
  LoaderCircle,
  RotateCcw,
  ScanLine,
  ShieldCheck,
  Sparkles,
  Sprout,
  Upload,
  X,
} from 'lucide-react'
import { detectCropDisease } from '../api/diseaseApi'
import { translate } from '../api/translations'

const MAX_BYTES = 10 * 1024 * 1024
const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp']

function formatApiError(error) {
  if (error.response?.data?.detail) return error.response.data.detail
  if (error.code === 'ECONNABORTED') return 'The analysis took too long. Please try again.'
  if (!error.response) return 'Could not reach the analysis service. Check that the API is running.'
  return 'We could not analyze this image. Please try another one.'
}

function ConfidenceBar({ value, language }) {
  return (
    <div className="mt-3">
      <div className="mb-2 flex items-center justify-between text-xs font-semibold text-slate-500">
        <span>{translate(language, 'Model confidence')}</span>
        <span className="text-forest-700">{value.toFixed(1)}%</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-forest-100" role="progressbar" aria-valuenow={value} aria-valuemin="0" aria-valuemax="100" aria-label={language === 'ta' ? `${translate(language, 'Model confidence')}: ${value.toFixed(1)} சதவீதம்` : `Model confidence ${value.toFixed(1)} percent`}>
        <div className="h-full rounded-full bg-forest-600 transition-all duration-700" style={{ width: `${Math.min(100, Math.max(0, value))}%` }} />
      </div>
    </div>
  )
}

export default function CropDiseaseDetection() {
  const inputRef = useRef(null)
  const [language, setLanguage] = useState(() => window.localStorage.getItem('agrinexa-language') || 'en')
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [dragging, setDragging] = useState(false)
  const [error, setError] = useState('')
  const t = (text) => translate(language, text)

  useEffect(() => {
    window.localStorage.setItem('agrinexa-language', language)
    document.documentElement.lang = language === 'ta' ? 'ta' : 'en'
  }, [language])

  function reset() {
    setFile(null)
    setPreview('')
    setResult(null)
    setError('')
    if (inputRef.current) inputRef.current.value = ''
  }

  function selectFile(nextFile) {
    setError('')
    setResult(null)
    if (!nextFile) return
    if (!ALLOWED_TYPES.includes(nextFile.type)) {
      setError('Choose a JPEG, PNG, or WebP image.')
      return
    }
    if (nextFile.size > MAX_BYTES) {
      setError('This image is larger than 10 MB. Choose a smaller image.')
      return
    }
    if (preview) URL.revokeObjectURL(preview)
    setFile(nextFile)
    setPreview(URL.createObjectURL(nextFile))
  }

  async function handleDetect() {
    if (!file || loading) return
    setLoading(true)
    setError('')
    try {
      setResult(await detectCropDisease(file))
    } catch (requestError) {
      setError(t(formatApiError(requestError)))
    } finally {
      setLoading(false)
    }
  }

  function handleDrop(event) {
    event.preventDefault()
    setDragging(false)
    selectFile(event.dataTransfer.files?.[0])
  }

  return (
    <div className="min-h-screen bg-canvas text-slate-800">
      <header className="border-b border-forest-900/5 bg-white/80 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4 sm:px-8">
          <a className="flex items-center gap-3" href="#home" aria-label="AgriNexa home">
            <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-forest-900 text-white"><Sprout size={21} strokeWidth={1.8} /></span>
            <span className="font-display text-lg font-extrabold tracking-tight text-forest-900">AgriNexa<span className="text-forest-600">.</span></span>
          </a>
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              className="rounded-full border border-forest-100 bg-forest-50 px-3 py-2 text-xs font-bold text-forest-700 transition hover:bg-forest-100 sm:px-3.5"
              onClick={() => setLanguage((current) => current === 'en' ? 'ta' : 'en')}
              aria-label={language === 'en' ? 'தமிழில் மாற்றவும்' : 'Switch to English'}
              title={language === 'en' ? 'தமிழில் மாற்றவும்' : 'Switch to English'}
            >
              {language === 'en' ? 'தமிழ்' : 'English'}
            </button>
            <button type="button" className="flex items-center gap-2 rounded-full px-3 py-2 text-sm font-semibold text-slate-600 transition hover:bg-forest-50 hover:text-forest-700" onClick={() => document.getElementById('how-it-works')?.scrollIntoView({ behavior: 'smooth' })}>
              <CircleHelp size={17} /> <span className="hidden sm:inline">{t('How it works')}</span>
            </button>
          </div>
        </div>
      </header>

      <main id="home" className="mx-auto max-w-7xl px-5 pb-16 pt-10 sm:px-8 sm:pt-14">
        <section className="grid gap-10 lg:grid-cols-[0.88fr_1.12fr] lg:items-center lg:gap-16">
          <div className="max-w-xl">
            <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-forest-100 bg-white px-3.5 py-2 text-xs font-bold uppercase tracking-[0.14em] text-forest-700 shadow-sm">
              <Sparkles size={14} /> {t('AI-powered crop care')}
            </div>
            <h1 className="font-display text-4xl font-extrabold leading-[1.08] tracking-tight text-forest-900 sm:text-5xl lg:text-[3.55rem]">
              {t('A healthier harvest ')}<span className="text-forest-600">{t('starts with a leaf.')}</span>
            </h1>
            <p className="mt-5 max-w-lg text-base leading-7 text-slate-600 sm:text-lg">
              {t('Upload a clear crop leaf photo for an AI-assisted disease screening and practical next steps.')}
            </p>
            <div className="mt-7 flex flex-wrap gap-x-5 gap-y-3 text-sm font-medium text-slate-600">
              <span className="inline-flex items-center gap-2"><CheckCircle2 size={17} className="text-forest-600" /> {t('Quick image screening')}</span>
              <span className="inline-flex items-center gap-2"><ShieldCheck size={17} className="text-forest-600" /> {t('Not stored by this API')}</span>
            </div>
            <div className="mt-9 hidden items-center gap-3 border-t border-forest-900/10 pt-6 lg:flex">
              <div className="flex -space-x-2">
                <span className="grid h-9 w-9 place-items-center rounded-full border-2 border-canvas bg-[#e7c8a5] text-sm">🌱</span>
                <span className="grid h-9 w-9 place-items-center rounded-full border-2 border-canvas bg-[#e9d2af] text-sm">🌿</span>
                <span className="grid h-9 w-9 place-items-center rounded-full border-2 border-canvas bg-[#d9e6ce] text-sm">🍃</span>
              </div>
              <p className="text-xs leading-5 text-slate-500">{t('Built to support informed')}<br />{t('crop-care decisions.')}</p>
            </div>
          </div>

          <section className="rounded-[2rem] border border-white bg-white p-4 shadow-card sm:p-6" aria-label={t('Analyze a crop leaf')}>
            <div className="flex items-start justify-between gap-4 px-1 pb-4 sm:px-2">
              <div>
                <p className="text-xs font-bold uppercase tracking-[0.16em] text-forest-600">{t('Leaf check')}</p>
                <h2 className="mt-1 font-display text-xl font-extrabold tracking-tight text-forest-900 sm:text-2xl">{t('Analyze a crop leaf')}</h2>
              </div>
              <span className="rounded-xl bg-forest-50 p-2.5 text-forest-700"><ScanLine size={21} /></span>
            </div>

            {!preview ? (
              <div
                className={`group relative flex min-h-[300px] cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed px-5 py-8 text-center transition sm:min-h-[340px] ${dragging ? 'border-forest-600 bg-forest-50' : 'border-slate-200 bg-[#fbfcfa] hover:border-forest-400 hover:bg-forest-50/50'}`}
                onClick={() => inputRef.current?.click()}
                onDragOver={(event) => { event.preventDefault(); setDragging(true) }}
                onDragLeave={() => setDragging(false)}
                onDrop={handleDrop}
                onKeyDown={(event) => { if (event.key === 'Enter' || event.key === ' ') inputRef.current?.click() }}
                role="button"
                tabIndex={0}
                aria-label={t('Drop a leaf photo here')}
              >
                <input ref={inputRef} className="sr-only" type="file" accept="image/jpeg,image/png,image/webp" onChange={(event) => selectFile(event.target.files?.[0])} />
                <span className="mb-5 flex h-[76px] w-[76px] items-center justify-center rounded-[1.6rem] bg-white text-forest-600 shadow-sm ring-1 ring-forest-900/5 transition group-hover:-translate-y-1"><CloudUpload size={34} strokeWidth={1.6} /></span>
                <p className="font-display text-lg font-bold text-slate-800">{t('Drop a leaf photo here')}</p>
                <p className="mt-1 text-sm text-slate-500">{t('or click to browse your files')}</p>
                <span className="mt-6 inline-flex items-center gap-2 rounded-xl bg-forest-700 px-4 py-2.5 text-sm font-bold text-white shadow-sm"><Upload size={16} /> {t('Choose image')}</span>
                <p className="mt-4 text-xs text-slate-400">{t('JPG, PNG or WebP')} <span className="mx-1">·</span> {t('Max 10 MB')}</p>
              </div>
            ) : (
              <div className="relative min-h-[300px] overflow-hidden rounded-2xl bg-slate-900 sm:min-h-[340px]">
                <img src={preview} alt={t('Selected crop leaf preview')} className="absolute inset-0 h-full w-full object-contain" />
                <button type="button" onClick={reset} aria-label={t('Remove selected image')} className="absolute right-3 top-3 rounded-full bg-black/55 p-2 text-white backdrop-blur transition hover:bg-black/75"><X size={17} /></button>
                <div className="absolute inset-x-0 bottom-0 flex items-center gap-3 bg-gradient-to-t from-black/75 to-transparent px-4 pb-4 pt-12 text-left text-white">
                  <span className="rounded-lg bg-white/15 p-2 backdrop-blur"><FileImage size={18} /></span>
                  <span className="min-w-0 flex-1 truncate text-sm font-semibold">{file?.name}</span>
                  <span className="shrink-0 text-xs text-white/75">{(file.size / (1024 * 1024)).toFixed(2)} MB</span>
                </div>
              </div>
            )}

            {error && <div role="alert" className="mt-4 flex items-start gap-2 rounded-xl border border-rose-100 bg-rose-50 px-4 py-3 text-sm text-rose-700"><X size={17} className="mt-0.5 shrink-0" /><span>{error}</span></div>}

            <div className="mt-4 flex flex-col gap-3 sm:flex-row">
              <button type="button" onClick={handleDetect} disabled={!file || loading} className="inline-flex min-h-12 flex-1 items-center justify-center gap-2 rounded-xl bg-forest-700 px-5 py-3 text-sm font-bold text-white shadow-sm transition hover:bg-forest-900 disabled:cursor-not-allowed disabled:bg-slate-300">
                {loading ? <><LoaderCircle className="animate-spin" size={18} /> {t('Analyzing leaf...')}</> : <>{t('Detect disease')} <ArrowRight size={17} /></>}
              </button>
              {result && <button type="button" onClick={reset} className="inline-flex min-h-12 items-center justify-center gap-2 rounded-xl border border-slate-200 px-5 py-3 text-sm font-bold text-slate-600 transition hover:border-forest-200 hover:bg-forest-50 hover:text-forest-700"><RotateCcw size={16} /> {t('New image')}</button>}
            </div>
            {loading && <p className="mt-3 text-center text-xs text-slate-500">{t('The first analysis may take a little longer while the model starts.')}</p>}
          </section>
        </section>

        {result && (
          <section className="mt-8 animate-[fadeIn_.35s_ease-out] rounded-[1.75rem] border border-forest-100 bg-white p-5 shadow-card sm:p-7" aria-live="polite">
            <div className="flex flex-col gap-6 md:flex-row md:items-start">
              <div className="flex min-w-0 flex-1 gap-4">
                <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-forest-50 text-forest-700"><Leaf size={23} /></span>
                <div className="min-w-0">
                  <p className="text-xs font-bold uppercase tracking-[0.14em] text-forest-600">{t('Screening result')} · {t(result.crop_name)}</p>
                  <h2 className="mt-1 font-display text-2xl font-extrabold tracking-tight text-forest-900">{t(result.predicted_disease)}</h2>
                  <ConfidenceBar value={result.confidence_percentage} language={language} />
                </div>
              </div>
              <div className="inline-flex max-w-full items-start gap-2 rounded-xl bg-amber-50 px-3.5 py-3 text-xs leading-5 text-amber-900 md:max-w-sm">
                <CircleHelp size={16} className="mt-0.5 shrink-0" /> {t('AI screening is not a laboratory diagnosis. Confirm uncertain or severe symptoms with a local agronomist.')}
              </div>
            </div>
            <div className="mt-6 grid gap-5 border-t border-slate-100 pt-6 md:grid-cols-2">
              <div>
                <h3 className="flex items-center gap-2 text-sm font-bold text-slate-800"><Sparkles size={16} className="text-forest-600" /> {t('About this result')}</h3>
                <p className="mt-2 text-sm leading-6 text-slate-600">{t(result.information)}</p>
              </div>
              <div>
                <h3 className="flex items-center gap-2 text-sm font-bold text-slate-800"><Check size={16} className="text-forest-600" /> {t('Recommended next steps')}</h3>
                <ul className="mt-2 space-y-2">
                  {result.recommended_actions.map((action) => <li key={action} className="flex gap-2 text-sm leading-6 text-slate-600"><ChevronRight size={16} className="mt-1 shrink-0 text-forest-600" />{t(action)}</li>)}
                </ul>
              </div>
            </div>
          </section>
        )}

        <section id="how-it-works" className="mt-14 border-t border-forest-900/10 pt-8">
          <div className="mb-5 flex items-end justify-between gap-4">
            <div><p className="text-xs font-bold uppercase tracking-[0.16em] text-forest-600">{t('Simple by design')}</p><h2 className="mt-1 font-display text-xl font-extrabold text-forest-900">{t('From photo to next step')}</h2></div>
            <span className="hidden text-xs text-slate-400 sm:inline">{t('A helpful starting point, wherever you grow.')}</span>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            {[
              { icon: Upload, title: 'Add a leaf photo', text: 'Choose a clear image of the affected leaf.' },
              { icon: ScanLine, title: 'Get an AI screening', text: 'A trained model compares it with known crop classes.' },
              { icon: Sprout, title: 'Explore next steps', text: 'Review practical guidance and verify when needed.' },
            ].map(({ icon: Icon, title, text }, index) => <div key={title} className="flex gap-3 rounded-2xl border border-forest-900/5 bg-white/70 p-4"><span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-forest-50 text-forest-700"><Icon size={19} /></span><div><p className="text-sm font-bold text-slate-800"><span className="mr-1.5 text-forest-600">0{index + 1}</span>{t(title)}</p><p className="mt-1 text-xs leading-5 text-slate-500">{t(text)}</p></div></div>)}
          </div>
          <p className="mt-6 text-center text-xs leading-5 text-slate-400">{t('For informational purposes only. Model performance depends on image quality and the classes represented in the training data.')}</p>
        </section>
      </main>
      <footer className="border-t border-forest-900/5 bg-white/60 px-5 py-5 text-center text-xs text-slate-400">© {new Date().getFullYear()} AgriNexa <span className="mx-2">·</span> Growing better, together</footer>
    </div>
  )
}
