// The only module that talks to the network: a client generated from openapi/openapi.json.
import createClient from "openapi-fetch";
import type { components, paths } from "./api";

export const api = createClient<paths>({ baseUrl: "", credentials: "same-origin" });
export type Overview = components["schemas"]["Overview"];
export type Quote = components["schemas"]["Quote"];
export type Requirement = components["schemas"]["Requirement"];
export type Contradiction = components["schemas"]["Contradiction"];
export type Action = components["schemas"]["Action"];
export type Topic = components["schemas"]["Topic"];
