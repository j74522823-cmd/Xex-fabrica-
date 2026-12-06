#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include <arpa/inet.h>
#include <ifaddrs.h>
#include <netinet/in.h>
#include <sys/socket.h>

#include "xsdk/log.h"

#define SERVER_PORT 8080
#define REQUEST_CAPACITY 4096
#define URL_CAPACITY 1024

/* XAM requires LAN sockets to opt out of the title's secure socket layer. */
#define XAM_OPT_DISABLE_SECURITY 0x5801

static char pending_url[URL_CAPACITY];

static const char INDEX_HTML[] =
"<!doctype html>\n"
"<html lang=\"pt-BR\"><head><meta charset=\"utf-8\">"
"<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
"<title>WebCast360</title><style>"
"body{font:16px system-ui;background:#10151d;color:#edf2f7;max-width:620px;margin:40px auto;padding:0 18px}"
"h1{color:#8bd5ff}main{background:#1c2633;padding:22px;border-radius:14px}"
"input,button{box-sizing:border-box;width:100%;padding:13px;margin:8px 0;border-radius:8px;border:0;font-size:16px}"
"button{background:#2386c8;color:white;font-weight:700}small{color:#b6c4d2}.status{padding:12px;background:#111923;border-radius:8px}"
"</style></head><body><h1>WebCast360</h1><main>"
"<p>Controle remoto do receptor Xbox 360.</p>"
"<div class=\"status\" id=\"status\">Conectado ao receptor. Player de vídeo ainda não integrado.</div>"
"<form id=\"send\"><label for=\"url\">URL direta do vídeo</label>"
"<input id=\"url\" type=\"url\" placeholder=\"https://servidor/video.mp4\" required>"
"<button type=\"submit\">Enviar URL ao Xbox</button></form>"
"<small>Esta versão testa a comunicação pela rede. Enviar uma URL ainda não inicia a reprodução.</small>"
"</main><script>"
"const statusBox=document.getElementById('status');"
"document.getElementById('send').addEventListener('submit',async e=>{"
"e.preventDefault();statusBox.textContent='Enviando URL...';"
"try{const r=await fetch('/play',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:'url='+encodeURIComponent(document.getElementById('url').value)});"
"const j=await r.json();statusBox.textContent=j.message||'Resposta recebida do Xbox.';"
"}catch(err){statusBox.textContent='Falha ao comunicar com o Xbox.';}});"
"</script></body></html>\n";

static int send_all(int fd, const char *data, size_t length)
{
	size_t sent = 0;
	while (sent < length) {
		ssize_t n = send(fd, data + sent, length - sent, 0);
		if (n <= 0)
			return -1;
		sent += (size_t)n;
	}
	return 0;
}

static void send_response(int fd, const char *status, const char *content_type, const char *body)
{
	char header[512];
	size_t body_length = strlen(body);
	int header_length = snprintf(header, sizeof(header),
		"HTTP/1.1 %s\r\n"
		"Content-Type: %s; charset=utf-8\r\n"
		"Content-Length: %u\r\n"
		"Connection: close\r\n"
		"Cache-Control: no-store\r\n\r\n",
		status, content_type, (unsigned)body_length);

	if (header_length > 0 && (size_t)header_length < sizeof(header)) {
		send_all(fd, header, (size_t)header_length);
		send_all(fd, body, body_length);
	}
}

static int enable_lan_socket(int fd)
{
	int enabled = 1;
	if (setsockopt(fd, SOL_SOCKET, XAM_OPT_DISABLE_SECURITY, &enabled, sizeof(enabled)) != 0) {
		xsdk_log_write("WebCast360: setsockopt LAN failed: %d", errno);
		return -1;
	}
	return 0;
}

static void log_console_ip(void)
{
	struct ifaddrs *interfaces = NULL;
	if (getifaddrs(&interfaces) != 0) {
		xsdk_log_write("WebCast360: IP indisponivel; verifique a rede do console");
		return;
	}

	for (struct ifaddrs *it = interfaces; it; it = it->ifa_next) {
		if (it->ifa_addr && it->ifa_addr->sa_family == AF_INET) {
			struct sockaddr_in *address = (struct sockaddr_in *)it->ifa_addr;
			char text[INET_ADDRSTRLEN];
			if (inet_ntop(AF_INET, &address->sin_addr, text, sizeof(text))) {
				xsdk_log_write("WebCast360: abra http://%s:%d no celular", text, SERVER_PORT);
				break;
			}
		}
	}
	freeifaddrs(interfaces);
}

static int read_http_request(int fd, char *buffer, size_t capacity)
{
	size_t used = 0;
	size_t expected_total = 0;
	bool have_headers = false;

	while (used + 1 < capacity) {
		ssize_t n = recv(fd, buffer + used, capacity - used - 1, 0);
		if (n <= 0)
			return -1;
		used += (size_t)n;
		buffer[used] = '\0';

		if (!have_headers) {
			char *end = strstr(buffer, "\r\n\r\n");
			if (end) {
				size_t header_size = (size_t)(end - buffer) + 4;
				size_t content_length = 0;
				char *length_header = strstr(buffer, "Content-Length:");
				if (length_header && length_header < end)
					content_length = (size_t)strtoul(length_header + 15, NULL, 10);
				expected_total = header_size + content_length;
				have_headers = true;
			}
		}
		if (have_headers && used >= expected_total)
			return (int)used;
	}
	return -1;
}

static void decode_form_url(const char *body, char *output, size_t output_size)
{
	const char *value = strstr(body, "url=");
	size_t used = 0;
	if (!value) {
		output[0] = '\0';
		return;
	}
	value += 4;
	while (*value && *value != '&' && used + 1 < output_size) {
		if (*value == '+' ) {
			output[used++] = ' ';
			value++;
		} else if (*value == '%' && value[1] && value[2]) {
			char hex[3] = { value[1], value[2], '\0' };
			output[used++] = (char)strtoul(hex, NULL, 16);
			value += 3;
		} else {
			output[used++] = *value++;
		}
	}
	output[used] = '\0';
}

static void handle_client(int client)
{
	char request[REQUEST_CAPACITY];
	char method[8] = { 0 };
	char path[128] = { 0 };
	int length = read_http_request(client, request, sizeof(request));
	if (length < 0)
		return;

	if (sscanf(request, "%7s %127s", method, path) != 2)
		return;

	if (strcmp(method, "GET") == 0 && strcmp(path, "/") == 0) {
		send_response(client, "200 OK", "text/html", INDEX_HTML);
	} else if (strcmp(method, "GET") == 0 && strcmp(path, "/status") == 0) {
		send_response(client, "200 OK", "application/json",
			"{\"receiver\":\"ready\",\"player\":\"not_implemented\"}");
	} else if (strcmp(method, "POST") == 0 && strcmp(path, "/play") == 0) {
		char *body = strstr(request, "\r\n\r\n");
		char message[1400];
		if (!body) {
			send_response(client, "400 Bad Request", "application/json",
				"{\"accepted\":false,\"message\":\"Requisicao invalida.\"}");
			return;
		}
		body += 4;
		decode_form_url(body, pending_url, sizeof(pending_url));
		if (strncmp(pending_url, "http://", 7) != 0 &&
		    strncmp(pending_url, "https://", 8) != 0) {
			send_response(client, "400 Bad Request", "application/json",
				"{\"accepted\":false,\"message\":\"Informe uma URL HTTP ou HTTPS.\"}");
			pending_url[0] = '\0';
			return;
		}
		xsdk_log_write("WebCast360: URL recebida (reproducao ainda nao implementada)");
		snprintf(message, sizeof(message),
			"{\"accepted\":true,\"message\":\"URL recebida pelo Xbox. O player ainda sera integrado.\"}");
		send_response(client, "202 Accepted", "application/json", message);
	} else {
		send_response(client, "404 Not Found", "text/plain", "Not found");
	}
}

int main(void)
{
	struct sockaddr_in address;
	int server;

	xsdk_log_write("WebCast360: iniciando receptor HTTP");
	log_console_ip();

	server = socket(AF_INET, SOCK_STREAM, 0);
	if (server < 0) {
		xsdk_log_write("WebCast360: socket falhou: %d", errno);
		return 1;
	}
	if (enable_lan_socket(server) != 0) {
		close(server);
		return 1;
	}

	memset(&address, 0, sizeof(address));
	address.sin_family = AF_INET;
	address.sin_port = htons(SERVER_PORT);
	address.sin_addr.s_addr = htonl(INADDR_ANY);

	if (bind(server, (struct sockaddr *)&address, sizeof(address)) != 0) {
		xsdk_log_write("WebCast360: bind falhou: %d", errno);
		close(server);
		return 1;
	}
	if (listen(server, 4) != 0) {
		xsdk_log_write("WebCast360: listen falhou: %d", errno);
		close(server);
		return 1;
	}

	xsdk_log_write("WebCast360: servidor ativo na porta %d", SERVER_PORT);
	for (;;) {
		struct sockaddr_in peer;
		socklen_t peer_length = sizeof(peer);
		int client = accept(server, (struct sockaddr *)&peer, &peer_length);
		if (client < 0) {
			xsdk_log_write("WebCast360: accept falhou: %d", errno);
			continue;
		}
		if (enable_lan_socket(client) == 0)
			handle_client(client);
		close(client);
	}

	close(server);
	return 0;
}
