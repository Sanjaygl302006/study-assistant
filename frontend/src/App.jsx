import { useEffect, useState } from 'react'

const API = 'http://127.0.0.1:8000'

export default function App() {
  const [subjects, setSubjects] = useState([])
  const [subject, setSubject] = useState('Science')
  const [questions, setQuestions] = useState([])
  const [answers, setAnswers] = useState({})
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    fetch(`${API}/subjects`).then(r => r.json()).then(data => {
      if (Array.isArray(data) && data.length) {
        setSubjects(data)
        setSubject(data[0])
      }
    }).catch(() => setError('Cannot connect to backend. Start FastAPI on port 8000.'))
  }, [])

  useEffect(() => {
    setLoading(true)
    fetch(`${API}/questions?subject=${encodeURIComponent(subject)}&limit=20`)
      .then(r => { if (!r.ok) throw new Error('Could not load questions'); return r.json() })
      .then(data => { setQuestions(data); setAnswers({}); setError('') })
      .catch(err => setError(err.message))
      .finally(() => setLoading(false))
  }, [subject])

  const score = questions.filter(q =>
    (answers[q.id] || '').trim().toLowerCase() === q.correct_answer.trim().toLowerCase()
  ).length

  return (
    <main className="container">
      <header>
        <div className="eyebrow">BCS515B · ARTIFICIAL INTELLIGENCE</div>
        <h1>Personal Study Assistant</h1>
        <p>Practice questions and check your understanding.</p>
      </header>

      <section className="panel controls">
        <label htmlFor="subject">Choose subject</label>
        <select id="subject" value={subject} onChange={e => setSubject(e.target.value)}>
          {(subjects.length ? subjects : ['Science', 'Physics', 'Chemistry', 'Biology']).map(s =>
            <option key={s} value={s}>{s}</option>
          )}
        </select>
        <span className="count">{questions.length} questions</span>
      </section>

      {error && <div className="notice">{error}</div>}
      {loading && <p>Loading questions…</p>}

      <section className="question-list">
        {questions.map((q, index) => {
          const answered = answers[q.id] !== undefined
          const correct = answered && answers[q.id].trim().toLowerCase() === q.correct_answer.trim().toLowerCase()
          return (
            <article className="panel question" key={q.id}>
              <div className="question-number">QUESTION {index + 1}</div>
              <h2>{q.question}</h2>
              <input
                value={answers[q.id] || ''}
                onChange={e => setAnswers(old => ({ ...old, [q.id]: e.target.value }))}
                placeholder="Type your answer"
                aria-label={`Answer question ${index + 1}`}
              />
              {answered && (
                <div className={correct ? 'feedback good' : 'feedback'}>
                  {correct ? 'Correct!' : `Correct answer: ${q.correct_answer}`}
                  {q.explanation && <p>{q.explanation}</p>}
                </div>
              )}
            </article>
          )
        })}
      </section>

      {questions.length > 0 && (
        <section className="panel result">
          <strong>Current score: {score} / {questions.length}</strong>
          <button onClick={() => setAnswers({})}>Reset answers</button>
        </section>
      )}
      <footer>Starter educational project · React + FastAPI + MySQL</footer>
    </main>
  )
}
