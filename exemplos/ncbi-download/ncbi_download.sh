#!/bin/bash
# Micheli Cristina Dias

# Variáveis padrão
VERBOSE=0
INPUT_FILE=""
OUTPUT_FILE="lista_download.txt"
URL="https://ftp.ncbi.nlm.nih.gov/genomes/ASSEMBLY_REPORTS/assembly_summary_genbank.txt"
OUTPUT_NCBI_FILE="assembly_summary_genbank.txt"
DOWNLOAD_INPUT_ENABLED=0
DOWNLOAD_ENABLED=0
DOWNLOAD_FILTER_NAME=""
DOWNLOAD_FILTER_ARG=""
FILTER_NAME=""
OUTPUT_FMT="20"
OUTPUT_DOWNLOAD="./"
OUTPUT_LIST_DOWNLOAD="./lista_download.txt"
LOG_PATH="./filter_ncbi.log"
FILTERED_DATA=""

# Funções de escrever mensagens
log_verbose_message() {
    [[ "$VERBOSE" -eq 1 ]] && echo "`date`: $1" | tee -a "$LOG_PATH"
}

log_error_message() {
    echo "`date`: $1" | tee -a "$LOG_PATH"
}

# Função de ajuda
show_help() {
  cat << EOF
Uso: $(basename "$0") [opções] [filtro] [filtros de download]

Opções:
  -h, --help               Exibe esta mensagem de ajuda e sai
  -v, --verbose            Ativa modo verboso
  -i, --input <arquivo>    Especifica o arquivo de entrada (obrigatório se download-input não for ativado)
  -di, --download-input    Faz Download de arquivo do url (obrigatório se input não for ativado)
  -u, --url                Altera url de download
  -o, --output  <arquivo>  Arquivo de saída
  -fmt, --outfmt <colunas> Indica os números das colunas e a ordem que elas deverão aparecer na saída
  -d, --download <DIR>     Faz Download de arquivo do url, após aplicação de filtro
final. Ex: “1,8,2,20“

Exemplos:
  $(basename "$0") -v -i entrada.txt -o saida.txt
  $(basename "$0") --verbose --download-input -o lista.txt
  $(basename "$0") --verbose --download-input -o lista.txt --url https://ftp.ncbi.nlm.nih.gov/genomes/ASSEMBLY_REPORTS/assembly_summary_genbank.txt
  $(basename "$0") --verbose --input assembly_summary_genbank.txt -o lista.txt --outfmt "1,8,2,20"
  $(basename "$0") --verbose --input assembly_summary_genbank.txt -o lista.txt --download "/home/user/downloads" --outfmt "1,8,2,20"

Filtros:
    -ac, --assembly-accession <arg>  Filtra por assembly_accession
    -bp, --bioproject <arg>          Filtra por bioproject
    -bs, --biosample <arg>           Filtra por biosample
    -ti, --taxid <arg>               Filtra por taxid
    -on, --organism-name <arg>       Filtra por organism_name
    -al, --assembly-level <arg>      Filtra por assembly_level
    Se nenhum filtro for especificado, todas as linhas serão listadas.

Exemplos:
  $(basename "$0") -v -i entrada.txt -o saida.txt -ac GCA_000001405.15
  $(basename "$0") --verbose --download-input -o lista.txt -al "Complete Genome" --outfmt "1,8,2,20"
  $(basename "$0") --verbose -di -o lista.txt -on "Pan troglodytes" --outfmt "1,8,2,20" --download "./genbank"

Filtros:
    -ac, --assembly-accession <arg>  Filtra por assembly_accession
    -bp, --bioproject <arg>          Filtra por bioproject
    -bs, --biosample <arg>           Filtra por biosample
    Se nenhum filtro for especificado, todas as linhas serão baixadas.
EOF
}

# Função de download
download_ncbi() {
    # Verifica se a possui um nome de arquivo válido, caso contrário, usa o nome padrão
    if [[ "$URL" =~ ([^/]+\.txt)$ ]]; then
        OUTPUT_NCBI_FILE="${BASH_REMATCH[1]}"
        log_verbose_message "Nome do arquivo extraído da URL: $OUTPUT_NCBI_FILE"
    else
        log_error_message "URL inválida ou não contém um nome de arquivo. Usando nome padrão: $OUTPUT_NCBI_FILE"
    fi
    # Verifica se o arquivo já existe
    if [[ -f "$OUTPUT_NCBI_FILE" ]]; then
        log_verbose_message "Arquivo '$OUTPUT_NCBI_FILE' já existe. Download não será realizado."
        INPUT_FILE="$OUTPUT_NCBI_FILE"
        return 1
    fi

    # Faz o download
    log_error_message "Baixando arquivo de $URL para '$OUTPUT_NCBI_FILE'..."
    wget -O "$OUTPUT_NCBI_FILE" "$URL"

    # Verifica se o download foi bem-sucedido
    if [[ $? -eq 0 ]]; then
        log_verbose_message "Download concluído com sucesso."
        INPUT_FILE="$OUTPUT_NCBI_FILE"
    else
        log_error_message "Erro ao baixar o arquivo."
        return 1
    fi
    return 0
}

# Função de filtrar o arquivo de entrada
filter_file() {
    local NAME="$1"
    local ARG="$2"
    log_verbose_message "Filtro aplicado: $NAME com argumento: $ARG"
    log_verbose_message "Arquivo de Entrada: $INPUT_FILE. Arquivo de saída: $OUTPUT_FILE"
    case $NAME in
    "assembly_accession")
        COLUNA=1
        ;;
    "bioproject")
        COLUNA=2
        ;;
    "biosample")
        COLUNA=3
        ;;
    "taxid")
        COLUNA=6
        ;;
    "organism_name")
        COLUNA=8
        ;;
    "assembly_level")
        COLUNA=12
        ;;    
    *)
        log_verbose_message "Nenhum filtro aplicado. Todas as linhas serão listadas."
        ;;
    esac
    if [[ "$COLUNA" =~ ^[0-9]+$ ]]; then
        awk -F '\t' -v filtro="$ARG" -v col="$COLUNA" -v outfmt="$OUTPUT_FMT" '
        BEGIN {
            n = split(outfmt, campos, ",")
        }
        $col ~ filtro {
            for(i=1; i<=n; i++) {
                printf "%s", $(campos[i])
                if(i<n) printf "\t"
            }
            printf "\n"
        }' "$INPUT_FILE" > "$OUTPUT_FILE"
    else
        awk -F '\t' -v outfmt="$OUTPUT_FMT" '
        BEGIN {
            n = split(outfmt, campos, ",")
        }
        {
            for(i=1; i<=n; i++) {
                printf "%s", $(campos[i])
                if(i<n) printf "\t"
            }
            printf "\n"
        }' "$INPUT_FILE" > "$OUTPUT_FILE"
    fi
    # Cria lista com links ftp (coluna 20)
    if [[ "$DOWNLOAD_ENABLED" -eq 1 ]]; then
        if [[ "$COLUNA" =~ ^[0-9]+$ ]]; then
            FILTERED_DATA=$(awk -F '\t' -v filtro="$ARG" -v col="$COLUNA" '{if($col ~ filtro) print $20}' "$INPUT_FILE" | tee -a "$OUTPUT_LIST_DOWNLOAD")
        else
            FILTERED_DATA=$(awk -F '\t' '{print $20}' "$INPUT_FILE" | tee -a "$OUTPUT_LIST_DOWNLOAD")
        fi
    fi
}

# Função de download de arquivos filtrados
download_filtered_files() {
    if [[ -z "$OUTPUT_DOWNLOAD" ]]; then
        mkdir -p "$OUTPUT_DOWNLOAD"
        log_verbose_message "Baixando arquivos filtrados para o diretório: $OUTPUT_DOWNLOAD"
    fi 

    if [[ "$FILTERED_DATA" == "" ]]; then
        log_error_message "Nenhum dado filtrado encontrado para download."
        return 1
    fi

    # Filtrar
    local NAME="$1"
    local ARG="$2"
    log_verbose_message "Filtro aplicado: $NAME com argumento: $ARG"
    case $NAME in
    "seq-type")
        if [[ "$ARG" == "aa" ]]; then
            FILE_FILTER=".*faa.*"
        elif
        [[ "$ARG" == "nt" ]]; then
            FILE_FILTER=".*fna.*"
        else
            log_error_message "Tipo de sequência desconhecido: $ARG"
            return 1
        fi
        ;;
    "file-type")
        if [[ "$ARG" == "all" ]]; then
            FILE_FILTER=".*"
        else
            FILE_FILTER=$(echo "$arg" | awk -F, '{for(i=1;i<=NF;i++) printf "\\.%s\\.*$", $i; if(NF>1) for(i=1;i<NF;i++) printf "|"}')
        fi
        ;;
    "file-suffix")
        FILE_FILTER=".*$ARG.*"
        ;;
    *)
        FILE_FILTER=".*"
        log_verbose_message "Nenhum filtro aplicado. Todas as linhas serão listadas."
        ;;
    esac

    for next in $FILTERED_DATA; do
        # Gera a lista de arquivos a baixar
        FILES_TO_DOWNLOAD=$(wget -qO- "$next" | grep -oP '(?<=href=")[^"]+' | grep -E "$FILE_FILTER" | while read file; do
            echo "$next/$file"
        done)

        # Só executa wget se houver arquivos válidos
        if [[ -n "$FILES_TO_DOWNLOAD" ]]; then
            wget -P "$OUTPUT_DOWNLOAD" $FILES_TO_DOWNLOAD
        else
            log_verbose_message "Nenhum arquivo correspondente encontrado em $next para o filtro $FILE_FILTER"
        fi
    done
}

# Parse manual dos argumentos
while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help)
        show_help
        exit 0
        ;;
    -v|--verbose)
        VERBOSE=1
        shift
        ;;6
    -di|--download-input)
        DOWNLOAD_INPUT_ENABLED=1
        log_verbose_message "Download de arquivo de entrada ativado."
        shift
        ;;
    -u|--url)
        URL="$2"
        log_verbose_message "URL alterada para: $URL"
        shift
        ;;
    -i|--input)
        INPUT_FILE="$2"
        log_verbose_message "Input file alterado para: $INPUT_FILE"
        shift 2
        ;;
    -o|--output)
        OUTPUT_FILE="$2"
        log_verbose_message "Output file alterado para: $OUTPUT_FILE"
        shift 2
        ;;
    -fmt|--outfmt)
        OUTPUT_FMT="$2"
        log_verbose_message "Output file alterado para: $OUTPUT_FILE"
        shift 2
        ;;
    -d|--download)
        DOWNLOAD_ENABLED=1
        if [[ -n "$2" && "$2" != -* ]]; then
            OUTPUT_DOWNLOAD="$2"
            log_verbose_message "Output de downloads será realizado no diretório: $OUTPUT_DOWNLOAD"
            shift 2
        else
            OUTPUT_DOWNLOAD="./"
            log_verbose_message "Output de downloads será realizado no diretório padrão: $OUTPUT_DOWNLOAD"
            shift
        fi
      ;;
    # Filtros
    # Cada filtro pode ser ativado com um argumento específico
    -ac|--assembly-accession)
        FILTER_NAME="assembly_accession"
        FILTER_ARG="$2"
        log_verbose_message "Filtro de $FILTER_NAME  ativado com argumento: $FILTER_ARG"
        shift 2
        ;;
    -bp|--bioproject)
        FILTER_NAME="bioproject"
        FILTER_ARG="$2"
        log_verbose_message "Filtro de $FILTER_NAME  ativado com argumento: $FILTER_ARG"
        shift 2
        ;;
    -bs|--biosample)
        FILTER_NAME="biosample"
        FILTER_ARG="$2"
        log_verbose_message "Filtro de $FILTER_NAME  ativado com argumento: $FILTER_ARG"
        shift 2
        ;;
    -ti|--taxid)
        FILTER_NAME="taxid"
        FILTER_ARG="$2"
        log_verbose_message "Filtro de $FILTER_NAME ativado com argumento: $FILTER_ARG"
        shift 2
        ;;
    -on|--organism-name)
        FILTER_NAME="organism_name"
        FILTER_ARG="$2"
        log_verbose_message "Filtro de $FILTER_NAME ativado com argumento: $FILTER_ARG"
        shift 2
        ;;
    -al|--assembly-level)
        FILTER_NAME="assembly_level"
        FILTER_ARG="$2"
        log_verbose_message "Filtro de $FILTER_NAME ativado com argumento: $FILTER_ARG"
        shift 2
        ;;
    # Filtros de download
    -st|--seq-type)
        DOWNLOAD_FILTER_NAME="seq-type"
        DOWNLOAD_FILTER_ARG="$2"
        log_verbose_message "Filtro de $DOWNLOAD_FILTER_NAME ativado"
        shift 2
        ;;
    -ft|--file-type)
        DOWNLOAD_FILTER_NAME="file-type"
        DOWNLOAD_FILTER_ARG="$2"
        log_verbose_message "Filtro de $DOWNLOAD_FILTER_NAME ativado"
        shift 2
        ;;
    -fs|--file-suffix)
        DOWNLOAD_FILTER_NAME="file-suffix"
        DOWNLOAD_FILTER_ARG="$2"
        log_verbose_message "Filtro de $DOWNLOAD_FILTER_NAME ativado"
        shift 2
        ;;
    --) # fim dos filtros e opções
        shift
        break
        ;;
    -*)
        log_error_message "Opção desconhecida: $1"
        show_help
        exit 1
        ;;
    *)
        # Argumento posicional ignorado ou armazenado conforme o caso
        shift
        ;;
  esac
done

# Download do arquivo se ativado
if [[ "$DOWNLOAD_INPUT_ENABLED" -eq 1 ]]; then
    download_ncbi
    log_verbose_message "Download terminado. Usando URL: $URL e arquivo: $OUTPUT_NCBI_FILE"
fi

# Verificação básica
if [[ -z "$INPUT_FILE" ]]; then
  log_error_message "Erro: arquivo de entrada é obrigatório (-i <arquivo>) ou download ativado (-d)."
  log_error_message "Ou com parâmetros longos (--input <arquivo>) ou download ativado (--download)."
  show_help
  exit 1
fi

# Exemplo de execução com verbosidade
log_verbose_message "Modo verboso ativado"
log_verbose_message "Arquivo de entrada: $INPUT_FILE"
log_verbose_message "Arquivo de saída: ${OUTPUT_FILE:-<não especificado>}"
log_verbose_message "Processando..."

# Filtro do arquivo
filter_file "$FILTER_NAME" "$FILTER_ARG"

# Download de arquivos filtrados se ativado
if [[ "$DOWNLOAD_ENABLED" -eq 1 ]]; then
    log_verbose_message "Download de arquivos filtrados ativado. Diretório: $OUTPUT_DOWNLOAD"
    download_filtered_files "$DOWNLOAD_FILTER_NAME" "$DOWNLOAD_FILTER_ARG"
fi

# (Exemplo fictício)
log_verbose_message "Fim do processamento."
exit 0