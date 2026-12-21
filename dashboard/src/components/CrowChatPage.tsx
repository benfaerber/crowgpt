import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";

import {
  fetchGenerationAudioUrl,
  forgetGenerations,
  requestGeneration,
  useGenerations,
} from "../api/client";
import type { ChatModel, Generation } from "../api/types";
import { DemoUsagePanel } from "./DemoUsagePanel";

/**
 * Chat with CrowGPT: pick a model, press a call-type button, the request
 * appears as your message, and the generated clip arrives as the reply bubble.
 *
 * The models and their buttons come from the server rather than being written
 * here, so the page cannot offer a model or a type the queue would refuse. A
 * model with no call types (the releases) takes a single bare "caw" request.
 * The thread is just the `generations` table in id order — a reload, another
 * browser, or tomorrow all see the same conversation, because the conversation
 * *is* the table.
 */

const REQUEST_LINE: Record<string, string> = {
  "alarm call": "An alarm call, please.",
  begging: "Some begging, please.",
  call: "A normal call, please.",
  song: "A song, please.",
};

const CAW_LINE = "A caw, please — your choice.";

function regionalCall(type: string) {
  if (type === "alarm call") return "caw";
  if (type === "begging") return "begging call";
  return type;
}

function requestLine({ call_type: call, region }: Generation) {
  if (!call) return CAW_LINE;
  if (region) return `A ${regionalCall(call)} from ${region}, please.`;
  return REQUEST_LINE[call] ?? call;
}

const MODEL_LABEL: Record<string, string> = {
  crowgpt1: "CrowGPT1",
  crowgpt2: "CrowGPT2",
  "model-longctx-ct": "CrowGPT3 candidate (old)",
  "model-longctx-ct-b32": "CrowGPT3 candidate",
  "model-calltype-region-0630-field": "Call type + region (experimental)",
};

function modelLabel(name: string): string {
  return MODEL_LABEL[name] ?? name;
}

function GeneratedAudio({ generation }: { generation: Generation }) {
  const [url, setUrl] = useState<string>();
  const [error, setError] = useState<string>();

  // The blob-URL dance from AudioPanel: <audio src> cannot carry the bearer
  // header, so fetch with it and hand the element an object URL instead.
  useEffect(() => {
    let created: string | undefined;
    let gone = false;
    fetchGenerationAudioUrl(generation.id)
      .then((u) => {
        created = u;
        if (gone) URL.revokeObjectURL(u);
        else setUrl(u);
      })
      .catch((e) => setError(e instanceof Error ? e.message : String(e)));
    return () => {
      gone = true;
      if (created) URL.revokeObjectURL(created);
    };
  }, [generation.id]);

  if (error) return <span className="chat-error">could not load the clip — {error}</span>;
  if (!url) return <span className="chat-meta">loading the clip…</span>;
  return <audio controls src={url} />;
}

function Exchange({ generation }: { generation: Generation }) {
  return (
    <li className="chat-exchange">
      <div className="chat-bubble chat-ask">
        {requestLine(generation)}
      </div>
      <span className="chat-meta chat-ask-meta">
        to {modelLabel(generation.model)}
      </span>
      <div className="chat-bubble chat-reply">
        {generation.state === "done" ? (
          <>
            <GeneratedAudio generation={generation} />
            <span className="chat-meta">
              {generation.region
                ? `${generation.region} · ${regionalCall(generation.call_type ?? "caw")}`
                : generation.call_type ?? "caw"} · {generation.duration_sec?.toFixed(1)}s ·
              seed {generation.seed} · {modelLabel(generation.model)}
            </span>
          </>
        ) : generation.state === "failed" ? (
          <span className="chat-error">
            The model could not answer — {generation.error}
          </span>
        ) : (
          <span className="chat-typing" aria-label="generating">
            <span /><span /><span />
          </span>
        )}
      </div>
    </li>
  );
}

export function CrowChatPage({ signedIn }: { signedIn: boolean }) {
  const feed = useGenerations(signedIn);
  const queryClient = useQueryClient();
  const [sending, setSending] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [modelName, setModelName] = useState("model-calltype");
  const [place, setPlace] = useState("");
  const endRef = useRef<HTMLDivElement>(null);

  const generations = feed.data?.generations ?? [];
  const models = feed.data?.models ?? [];
  const model: ChatModel | undefined =
    models.find((m) => m.name === modelName) ?? models[0];
  const region = model?.regions?.includes(place) ? place : model?.regions?.[0];

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [generations.length]);

  async function ask(callType?: string) {
    if (!model) return;
    setSending(true);
    setFailure(undefined);
    try {
      await requestGeneration(model.name, callType, region);
      await queryClient.invalidateQueries({ queryKey: ["generations"] });
    } catch (e) {
      setFailure(e instanceof Error ? e.message : String(e));
    } finally {
      setSending(false);
    }
  }

  function forget() {
    if (!confirm("Forget the whole conversation? The clips and their seeds go with it.")) return;
    setFailure(undefined);
    forgetGenerations()
      .then(() => queryClient.invalidateQueries({ queryKey: ["generations"] }))
      .catch((e) => setFailure(e instanceof Error ? e.message : String(e)));
  }

  return (
    <>
    <div className="card">
      <div className="chat-head">
        <h2>Crow Chat</h2>
        <span className="spacer" />
        <button
          className="ghost"
          title="Delete every exchange and its clip. Synthetic audio only — nothing kept here."
          disabled={generations.length === 0}
          onClick={forget}
        >
          Forget
        </button>
      </div>
      <p className="note">
        Pick a model, then ask for a call. CrowGPT generates a fresh synthetic clip
        and saves it only in this conversation.
      </p>
      {generations.length === 0 && !feed.isPending ? (
        <p className="chat-empty">Nothing asked yet. The buttons below start the conversation.</p>
      ) : (
        <ul className="chat-thread">
          {generations.map((g) => (
            <Exchange key={g.id} generation={g} />
          ))}
        </ul>
      )}
      <div ref={endRef} />
      {failure ? <p className="chat-error">Could not ask — {failure}</p> : null}
      <div className="chat-models" role="group" aria-label="Model">
        {models.map((m) => (
          <button
            key={m.name}
            className={m.name === model?.name ? "chat-model on" : "chat-model"}
            aria-pressed={m.name === model?.name}
            onClick={() => setModelName(m.name)}
          >
            {modelLabel(m.name)}
          </button>
        ))}
      </div>
      {region && (
        <div className="chat-region">
          <label>
            Region
            <select value={region} onChange={(e) => setPlace(e.target.value)}>
              {model?.regions?.map((name) => (
                <option key={name} value={name}>
                  {name === "Interior West" ? "Interior West (includes Utah)" : name}
                </option>
              ))}
            </select>
          </label>
          <span className="chat-meta">
            Pick a call type below. The “alarm call” label covers many caws.
            It doesn’t tell us whether a bird was alarmed.
          </span>
        </div>
      )}
      <div className="chat-buttons" role="group" aria-label="Call type">
        {model && model.call_types.length === 0 ? (
          <button disabled={sending} onClick={() => void ask()}>
            caw
          </button>
        ) : (
          (model?.call_types ?? []).map((t) => (
            <button key={t} disabled={sending} onClick={() => void ask(t)}>
              {region ? regionalCall(t) : t}
            </button>
          ))
        )}
      </div>
    </div>
    <DemoUsagePanel signedIn={signedIn} />
    </>
  );
}
