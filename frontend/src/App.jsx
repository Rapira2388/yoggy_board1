import { useEffect, useMemo, useState } from "react";

function PostBody({ text, postsById }) {
  const [openRef, setOpenRef] = useState(null);
  const parts = useMemo(() => text.split(/(>>\d+)/g), [text]);

  return (
    <>
      <p className="post-body">
        {parts.map((part, idx) => {
          const match = part.match(/^>>(\d+)$/);
          if (!match) return <span key={idx}>{part}</span>;
          const refId = Number(match[1]);
          return (
            <button
              key={idx}
              type="button"
              className="quote-ref"
              onClick={() => setOpenRef(openRef === refId ? null : refId)}
            >
              {part}
            </button>
          );
        })}
      </p>
      {openRef && postsById.get(openRef) && (
        <div className="inline-preview">
          <div className="meta">
            <span className="badge">
              <span
                className="dot"
                style={{ background: postsById.get(openRef).thread_color }}
              />
              {postsById.get(openRef).thread_tag}
            </span>
            <span>#{openRef}</span>
          </div>
          <p className="post-body">{postsById.get(openRef).body}</p>
        </div>
      )}
    </>
  );
}

export default function App() {
  const [section, setSection] = useState("view");
  const [boards, setBoards] = useState([]);
  const [threads, setThreads] = useState([]);
  const [activeThread, setActiveThread] = useState(null);
  const [books, setBooks] = useState([]);
  const [activeBook, setActiveBook] = useState(null);
  const [about, setAbout] = useState(null);

  const [quiet, setQuiet] = useState(false);
  const [dark, setDark] = useState(false);
  const [lightbox, setLightbox] = useState(null);
  const [error, setError] = useState("");

  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [note, setNote] = useState("");
  const [file, setFile] = useState(null);
  const [author, setAuthor] = useState("");
  const [annotation, setAnnotation] = useState("");
  const [captcha, setCaptcha] = useState({ question: "", token: "" });
  const [captchaAnswer, setCaptchaAnswer] = useState("");

  async function refreshCaptcha() {
    const res = await fetch("/api/captcha/");
    if (res.ok) {
      setCaptcha(await res.json());
      setCaptchaAnswer("");
    }
  }

  useEffect(() => {
    refreshCaptcha();
  }, []);

  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
  }, [dark]);

  useEffect(() => {
    fetch("/api/boards/")
      .then((r) => r.json())
      .then(setBoards)
      .catch(() => setError("Не удалось загрузить список досок"));
  }, []);

  useEffect(() => {
    setError("");
    setActiveThread(null);
    setActiveBook(null);

    if (section === "library") {
      fetch("/api/library/")
        .then((r) => r.json())
        .then(setBooks);
    } else if (section === "about") {
      fetch("/api/about/")
        .then((r) => r.json())
        .then(setAbout);
    } else {
      fetch(`/api/boards/${section}/threads/`)
        .then((r) => r.json())
        .then(setThreads);
    }
  }, [section]);

  const postsById = useMemo(() => {
    const map = new Map();
    if (activeThread?.posts) {
      for (const p of activeThread.posts) map.set(p.id, p);
    }
    return map;
  }, [activeThread]);

  async function openThread(id) {
    const res = await fetch(`/api/threads/${id}/`);
    setActiveThread(await res.json());
  }

  async function createThread(e) {
    e.preventDefault();
    setError("");
    const fd = new FormData();
    fd.append("title", title);
    fd.append("body", body);
    fd.append("note", note);
    fd.append("captcha_token", captcha.token);
    fd.append("captcha_answer", captchaAnswer);
    if (file) fd.append("image", file);

    const res = await fetch(`/api/boards/${section}/threads/`, {
      method: "POST",
      body: fd,
    });
    const data = await res.json();
    await refreshCaptcha();
    if (!res.ok) {
      setError(data.error || "Ошибка создания треда");
      return;
    }
    setTitle("");
    setBody("");
    setNote("");
    setFile(null);
    setActiveThread(data);
    const list = await fetch(`/api/boards/${section}/threads/`).then((r) =>
      r.json()
    );
    setThreads(list);
  }

  async function sendReply(e) {
    e.preventDefault();
    setError("");
    const fd = new FormData();
    fd.append("body", body);
    fd.append("note", note);
    fd.append("captcha_token", captcha.token);
    fd.append("captcha_answer", captchaAnswer);
    if (file) fd.append("image", file);

    const res = await fetch(`/api/threads/${activeThread.id}/`, {
      method: "POST",
      body: fd,
    });
    const data = await res.json();
    await refreshCaptcha();
    if (!res.ok) {
      setError(data.error || "Не удалось отправить ответ");
      return;
    }
    setBody("");
    setNote("");
    setFile(null);
    await openThread(activeThread.id);
  }

  async function uploadBook(e) {
    e.preventDefault();
    setError("");
    if (!file) {
      setError("Выбери файл книги (.fb2, .epub или .pdf)");
      return;
    }
    const fd = new FormData();
    fd.append("title", title);
    fd.append("author", author);
    fd.append("annotation", annotation);
    fd.append("file", file);

    const res = await fetch("/api/library/", { method: "POST", body: fd });
    const data = await res.json();
    if (!res.ok) {
      setError(JSON.stringify(data));
      return;
    }
    setTitle("");
    setAuthor("");
    setAnnotation("");
    setFile(null);
    setBooks(await fetch("/api/library/").then((r) => r.json()));
  }

  async function openBook(id) {
    const res = await fetch(`/api/library/${id}/`);
    setActiveBook(await res.json());
  }

  async function sendBookComment(e) {
    e.preventDefault();
    const res = await fetch(`/api/library/${activeBook.book.id}/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ body }),
    });
    if (res.ok) {
      setBody("");
      await openBook(activeBook.book.id);
    }
  }

  return (
    <div className="wrap">
      {!quiet && (
        <header className="topbar">
          <nav className="nav">
            {boards.map((b) => (
              <button
                key={b.slug}
                type="button"
                className={`tab ${section === b.slug ? "active" : ""}`}
                onClick={() => setSection(b.slug)}
              >
                /{b.slug}/ {b.title}
              </button>
            ))}
            <button
              type="button"
              className={`tab ${section === "library" ? "active" : ""}`}
              onClick={() => setSection("library")}
            >
              Библиотека
            </button>
            <button
              type="button"
              className={`tab ${section === "about" ? "active" : ""}`}
              onClick={() => setSection("about")}
            >
              О группе
            </button>
          </nav>

          <div className="nav">
            <button
              type="button"
              className="tab"
              onClick={() => setQuiet(true)}
            >
              Тихое чтение
            </button>
            <button
              type="button"
              className="tab"
              onClick={() => setDark((v) => !v)}
            >
              {dark ? "День" : "Ночь"}
            </button>
          </div>
        </header>
      )}

      {quiet && (
        <div style={{ marginBottom: 20 }}>
          <button
            type="button"
            className="btn ghost"
            onClick={() => setQuiet(false)}
          >
            Вернуть меню
          </button>
        </div>
      )}

      {error && <p className="muted">{error}</p>}
      {section !== "library" && section !== "about" && !activeThread && (
        <>
          {!quiet && (
            <form className="form" onSubmit={createThread}>
              <input
                className="input"
                placeholder="Заголовок треда (необязательно)"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
              <textarea
                className="input"
                rows={4}
                placeholder="Начать ветку..."
                value={body}
                onChange={(e) => setBody(e.target.value)}
                required
              />
              <input
                className="input"
                placeholder="Сноска на полях: текст, шлока, длительность"
                value={note}
                onChange={(e) => setNote(e.target.value)}
              />
              <div className="form-row">
                <label className="file-label">
                  {file ? file.name : "Прикрепить фото"}
                  <input
                    className="file-input"
                    type="file"
                    accept="image/*"
                    onChange={(e) => setFile(e.target.files?.[0] || null)}
                  />
                </label>

                <div className="captcha-box">
                  <button
                    type="button"
                    className="tab"
                    onClick={refreshCaptcha}
                    title="Обновить пример"
                  >
                    {captcha.question || "..."}
                  </button>
                  <input
                    className="input captcha-input"
                    inputMode="numeric"
                    placeholder="?"
                    value={captchaAnswer}
                    onChange={(e) => setCaptchaAnswer(e.target.value)}
                    required
                  />
                </div>

                <button className="btn" type="submit">
                  Создать тред
                </button>
              </div>
            </form>
          )}

          {threads.map((t) => (
            <article
              key={t.id}
              className="card clickable"
              style={{ opacity: 0.45 + t.vitality * 0.55 }}
              onClick={() => openThread(t.id)}
            >
              <div className="vitality">
                <span style={{ width: `${Math.round(t.vitality * 100)}%` }} />
              </div>
              <div className="meta">
                {t.op_post && (
                  <span className="badge">
                    <span
                      className="dot"
                      style={{ background: t.op_post.thread_color }}
                    />
                    {t.op_post.thread_tag}
                  </span>
                )}
                <span>#{t.id}</span>
                <span>ответов: {Math.max(0, t.posts_count - 1)}</span>
                {!t.is_alive && <span>угас (чтение)</span>}
              </div>
              {t.title && <h3 style={{ margin: "0 0 8px" }}>{t.title}</h3>}
              {t.op_post && <p className="post-body">{t.op_post.body}</p>}
              {t.op_post?.thumb && (
                <img className="thumb" src={t.op_post.thumb} alt="" />
              )}
            </article>
          ))}
        </>
      )}

      {activeThread && (
        <>
          {!quiet && (
            <button
              type="button"
              className="btn ghost"
              style={{ marginBottom: 16 }}
              onClick={() => setActiveThread(null)}
            >
              ← К списку тредов
            </button>
          )}

          <div className="vitality">
            <span
              style={{ width: `${Math.round(activeThread.vitality * 100)}%` }}
            />
          </div>

          {activeThread.title && (
            <h2 style={{ marginTop: 0 }}>{activeThread.title}</h2>
          )}

          {activeThread.posts.map((p) => (
            <article key={p.id} className="card">
              <div className="meta">
                <span className="badge">
                  <span
                    className="dot"
                    style={{ background: p.thread_color }}
                  />
                  {p.thread_tag}
                </span>
                <button
                  type="button"
                  className="quote-ref"
                  onClick={() => setBody((prev) => `${prev}>>${p.id} `)}
                >
                  #{p.id}
                </button>
              </div>
              <PostBody text={p.body} postsById={postsById} />
              {p.note && <div className="note">{p.note}</div>}
              {p.thumb && (
                <img
                  className="thumb"
                  src={p.thumb}
                  alt=""
                  onClick={() => setLightbox(p.image || p.thumb)}
                />
              )}
            </article>
          ))}

          {!quiet && activeThread.is_alive && (
            <form className="form" onSubmit={sendReply}>
              <textarea
                className="input"
                rows={4}
                placeholder="Ответ (нажми на #номер выше, чтобы процитировать)..."
                value={body}
                onChange={(e) => setBody(e.target.value)}
                required
              />
              <input
                className="input"
                placeholder="Сноска на полях (необязательно)"
                value={note}
                onChange={(e) => setNote(e.target.value)}
              />
              <div className="form-row">
                <label className="file-label">
                  {file ? file.name : "Прикрепить фото"}
                  <input
                    className="file-input"
                    type="file"
                    accept="image/*"
                    onChange={(e) => setFile(e.target.files?.[0] || null)}
                  />
                </label>

                <div className="captcha-box">
                  <button
                    type="button"
                    className="tab"
                    onClick={refreshCaptcha}
                    title="Обновить пример"
                  >
                    {captcha.question || "..."}
                  </button>
                  <input
                    className="input captcha-input"
                    inputMode="numeric"
                    placeholder="?"
                    value={captchaAnswer}
                    onChange={(e) => setCaptchaAnswer(e.target.value)}
                    required
                  />
                </div>

                <button className="btn" type="submit">
                  Ответить
                </button>
              </div>
            </form>
          )}
        </>
      )}

      {section === "library" && !activeBook && (
        <>
          <form className="form" onSubmit={uploadBook}>
            <input
              className="input"
              placeholder="Название книги"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
            />
            <input
              className="input"
              placeholder="Автор"
              value={author}
              onChange={(e) => setAuthor(e.target.value)}
            />
            <textarea
              className="input"
              rows={3}
              placeholder="Аннотация"
              value={annotation}
              onChange={(e) => setAnnotation(e.target.value)}
            />
            <div className="form-row">
              <label className="file-label">
                {file ? file.name : "Выбрать книгу (.fb2, .epub, .pdf)"}
                <input
                  className="file-input"
                  type="file"
                  accept=".fb2,.zip,.epub,.pdf"
                  onChange={(e) => setFile(e.target.files?.[0] || null)}
                />
              </label>
              <button className="btn" type="submit">
                Добавить книгу
              </button>
            </div>
          </form>

          {books.map((bk) => (
            <article
              key={bk.id}
              className="card clickable"
              onClick={() => openBook(bk.id)}
            >
              <h3 style={{ margin: "0 0 6px" }}>{bk.title}</h3>
              {bk.author && <div className="muted">{bk.author}</div>}
              {bk.annotation && (
                <p className="post-body" style={{ marginTop: 10 }}>
                  {bk.annotation}
                </p>
              )}
              <div className="meta" style={{ marginTop: 12, marginBottom: 0 }}>
                комментариев: {bk.comments_count}
              </div>
            </article>
          ))}
        </>
      )}

      {section === "library" && activeBook && (
        <>
          <button
            type="button"
            className="btn ghost"
            style={{ marginBottom: 16 }}
            onClick={() => setActiveBook(null)}
          >
            ← К библиотеке
          </button>

          <article className="card">
            <h2 style={{ marginTop: 0 }}>{activeBook.book.title}</h2>
            {activeBook.book.author && (
              <div className="muted">{activeBook.book.author}</div>
            )}
            {activeBook.book.annotation && (
              <p className="post-body" style={{ marginTop: 10 }}>
                {activeBook.book.annotation}
              </p>
            )}
            <a
              className="btn"
              style={{
                display: "inline-block",
                marginTop: 12,
                textDecoration: "none",
              }}
              href={activeBook.book.file}
              download
            >
              Скачать файл
            </a>
          </article>

          {activeBook.comments.map((c) => (
            <article key={c.id} className="card">
              <div className="meta">
                <span className="badge">
                  <span
                    className="dot"
                    style={{ background: c.thread_color }}
                  />
                  {c.thread_tag}
                </span>
              </div>
              <p className="post-body">{c.body}</p>
            </article>
          ))}

          <form className="form" onSubmit={sendBookComment}>
            <textarea
              className="input"
              rows={3}
              placeholder="Комментарий к книге..."
              value={body}
              onChange={(e) => setBody(e.target.value)}
              required
            />
            <button className="btn" type="submit">
              Оставить комментарий
            </button>
          </form>
        </>
      )}

      {section === "about" && about && (
        <article className="card">
          <h2 style={{ marginTop: 0 }}>{about.title}</h2>
          <p className="post-body">{about.description}</p>
          {about.telegram_url && (
            <a
              className="btn"
              style={{
                display: "inline-block",
                marginTop: 14,
                textDecoration: "none",
              }}
              href={about.telegram_url}
              target="_blank"
              rel="noreferrer"
            >
              Перейти в Telegram-группу
            </a>
          )}
        </article>
      )}

      {lightbox && (
        <div className="lightbox" onClick={() => setLightbox(null)}>
          <img src={lightbox} alt="" />
        </div>
      )}
    </div>
  );
}
