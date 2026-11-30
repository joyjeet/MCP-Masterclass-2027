using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json.Nodes;

namespace DevOpsMcp.Server;

/// <summary>
/// Canonical JSON + SHA-256 for approval binding. Same rules as Python devops_core/canonical.py, checked against the
/// shared vectors in contracts/canonical-vectors.v1.json: keys sorted ordinally, no whitespace, strings escaped like
/// Python json.dumps(ensure_ascii=True), only strings/arrays/objects. SHA-256 comes from the BCL (no custom crypto).
/// </summary>
public static class Canonical
{
    public const string Operation = "create_work_item";
    public const string Target = "sandbox:workitems";

    public static string Json(JsonNode? node)
    {
        var sb = new StringBuilder();
        Write(node, sb);
        return sb.ToString();
    }

    public static string BindingHash(JsonObject payload)
    {
        var doc = new JsonObject
        {
            ["operation"] = Operation,
            ["target"] = Target,
            ["params"] = payload.DeepClone(),
        };
        var bytes = Encoding.ASCII.GetBytes(Json(doc));
        return Convert.ToHexStringLower(SHA256.HashData(bytes));
    }

    static void Write(JsonNode? node, StringBuilder sb)
    {
        switch (node)
        {
            case JsonObject obj:
                sb.Append('{');
                var first = true;
                foreach (var kv in obj.OrderBy(k => k.Key, StringComparer.Ordinal))
                {
                    if (!first) sb.Append(',');
                    first = false;
                    WriteString(kv.Key, sb);
                    sb.Append(':');
                    Write(kv.Value, sb);
                }
                sb.Append('}');
                break;
            case JsonArray arr:
                sb.Append('[');
                for (var i = 0; i < arr.Count; i++)
                {
                    if (i > 0) sb.Append(',');
                    Write(arr[i], sb);
                }
                sb.Append(']');
                break;
            case JsonValue v when v.TryGetValue<string>(out var s):
                WriteString(s, sb);
                break;
            default:
                throw new ArgumentException("canonical payloads may contain only strings, arrays and objects");
        }
    }

    static void WriteString(string s, StringBuilder sb)
    {
        sb.Append('"');
        foreach (var c in s) // UTF-16 code units: astral characters become surrogate pairs, exactly like Python
        {
            switch (c)
            {
                case '"': sb.Append("\\\""); break;
                case '\\': sb.Append("\\\\"); break;
                case '\b': sb.Append("\\b"); break;
                case '\f': sb.Append("\\f"); break;
                case '\n': sb.Append("\\n"); break;
                case '\r': sb.Append("\\r"); break;
                case '\t': sb.Append("\\t"); break;
                default:
                    if (c < 0x20 || c > 0x7e) // Python escapes everything outside space..tilde, including DEL (0x7f)
                        sb.Append("\\u").Append(((int)c).ToString("x4", CultureInfo.InvariantCulture));
                    else
                        sb.Append(c);
                    break;
            }
        }
        sb.Append('"');
    }
}
