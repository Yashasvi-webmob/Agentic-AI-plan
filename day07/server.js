import express from "express";
import { Readable } from "node:stream";
import { pipeline } from "node:stream/promises";
const app = express();
// const router = Router.router()
const port = 4000;

app.use(express.json());

app.post("/chat", async (req, res) => {
  if (typeof req.body?.prompt != "string" || req.body.prompt.trim() == "") {
    return res.status(400).json({ message: "prompt is required" });
  }
  const GROQ_API_KEY = process.env.GROQ_API_KEY;
  const groqUrl = "https://api.groq.com/openai/v1/chat/completions";
  const controller = new AbortController();
  let chunks = 0;
  res.on("close", () => {
    if (!res.writableFinished) {
      console.log(
        `Client Disconnected: Left after ${chunks}. Aborting upstream`
      );
      controller.abort();
    }
  });
  try {
    const upstream = await fetch(groqUrl, {
      method: "POST",
      signal: controller.signal,
      headers: {
        Authorization: `Bearer ${GROQ_API_KEY}`,
        "Content-type": "application/json",
      },
      body: JSON.stringify({
        model: "openai/gpt-oss-20b",
        max_tokens: 2000,
        reasoning_effort: "low",
        messages: [
          {
            role: "user",
            content: req.body.prompt,
          },
        ],
        stream: true,
      }),
    });

    if (!upstream.ok) {
      const text = await upstream.text();
      return res.status(upstream.status).json({ message: text });
    }
    res.writeHead(200, {
      "Content-type": "text/event-stream",
      "Cache-control": "no-cache",
    });
    res.flushHeaders();
    const body = Readable.fromWeb(upstream.body);
    const done = pipeline(body, res);
    body.on("data", () => chunks++);
    try {
      await done;
    } catch (e) {
      if (e.code !== "ERR_STREAM_PREMATURE_CLOSE") throw e;  // client left: not a failure
      console.log("pipeline ended early:", e.code, "chunks:", chunks, "source destroyed:", body.destroyed);

    }
   
  } catch (error) {
    if (error.name === "AbortError") return;
    if (res.headersSent) return res.end();
    return res
      .status(502)
      .json({ message: "upstream failed. Abort Error Caught" });
  }

  return;
});

const server = app.listen(port, () => {
  console.log(`Listening Express app on port ${port}`);
});
