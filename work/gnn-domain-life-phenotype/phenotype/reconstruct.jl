# Decode the deterministic phenotype GNN profile without evaluating user code.
using SHA

function reconstruct(path)
    declarations = Dict{String,Int}()
    edges = Dict{String,String}()
    values = Dict{String,Vector{UInt8}}()
    rows = Vector{Vector{SubString{String}}}()
    section = ""
    digest = ""
    for line in eachline(path)
        if startswith(line, "## ")
            section = line[4:end]
        elseif isempty(line)
            continue
        elseif section == "StateSpaceBlock"
            line == "document[1,type=int]" && continue
            m = match(r"^(v[0-9a-f]{24})\[([0-9]+),type=int\]$", line)
            isnothing(m) && error("Invalid variable declaration")
            name, length_text = m.captures
            haskey(declarations, name) && error("Duplicate variable")
            declarations[name] = parse(Int, length_text)
        elseif section == "Connections"
            name, parent = split(line, '>')
            haskey(edges, name) && error("Duplicate edge")
            edges[name] = parent
        elseif section == "InitialParameterization"
            name, payload = split(line, '=')
            startswith(payload, "{") && endswith(payload, "}") || error("Invalid initializer")
            haskey(values, name) && error("Duplicate initializer")
            values[name] = parse.(UInt8, split(payload[2:end-1], ','))
        elseif section == "Footer"
            if startswith(line, "phenotype-fields-v1 ")
                digest = split(line)[2]
            else
                push!(rows, split(line))
            end
        end
    end
    keys(values) == keys(edges) == keys(declarations) || error("Inconsistent variables")
    length(rows) == length(values) || error("Incomplete bindings")
    result = IOBuffer()
    stack = Tuple{String,String,Int}[]
    for parts in rows
        length(parts) == 5 || error("Invalid binding")
        name, parent, kind, key, hexpath = parts
        pointer = hexpath == "-" ? "" : String(hex2bytes(hexpath))
        expected = "v" * bytes2hex(sha256("phenotype/v1:" * pointer))[1:24]
        name == expected || error("Variable path mismatch")
        payload = pop!(values, name)
        length(payload) == declarations[name] || error("Variable size mismatch")
        if parent == "-"
            position(result) == 0 && edges[name] == "document" || error("Invalid root")
        else
            edges[name] == parent || error("Inconsistent parent")
            while !isempty(stack) && last(stack)[1] != parent
                write(result, pop!(stack)[2])
            end
            isempty(stack) && error("Unbound parent")
            node, close, count = pop!(stack)
            count > 0 && write(result, ",")
            if close == "}"
                write(result, hex2bytes(key), ":")
            else
                String(hex2bytes(key)) == string(count) || error("Invalid array index")
            end
            push!(stack, (node, close, count+1))
        end
        if kind == "object" || kind == "array"
            payload == codeunits(kind == "object" ? "{" : "[") || error("Container mismatch")
            push!(stack, (name, kind == "object" ? "}" : "]", 0))
        elseif !(kind in ("string", "boolean", "number", "integer", "null"))
            error("Unknown field kind")
        end
        write(result, payload)
    end
    while !isempty(stack)
        write(result, pop!(stack)[2])
    end
    assembled = take!(result)
    bytes2hex(sha256(assembled)) == digest || error("Source digest mismatch")
    return assembled
end

write(stdout, reconstruct(only(ARGS)))
