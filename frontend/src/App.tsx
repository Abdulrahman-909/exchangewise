function App() {
  return (
    <main className="min-h-screen bg-background flex items-center justify-center p-6">

      <div className="w-full max-w-lg rounded-2xl bg-white p-10 shadow-lg text-center">

        <div className="mx-auto mb-6 flex h-20 w-20 items-center justify-center rounded-2xl bg-primary text-3xl font-bold text-white">
          EW
        </div>

        <h1 className="text-4xl font-bold text-sidebar">
          ExchangeWise
        </h1>

        <p className="mt-4 text-lg text-secondary">
          سیستم مدیریت صرافی و معاملات مالی
        </p>

        <div className="mt-6 rounded-lg bg-green-50 p-4 text-success">
          زیرساخت انترفیس آماده آزمایش است.
        </div>

        <button
          disabled
          className="mt-6 w-full rounded-lg bg-primary px-6 py-3 font-bold text-white"
        >
          ورود به سیستم
        </button>

        <p className="mt-6 text-sm text-secondary">
          ExchangeWise — Version 0.1.0
        </p>

      </div>

    </main>
  )
}

export default App