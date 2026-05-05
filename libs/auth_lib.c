#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>

#define MAX_USERS    64
#define MAX_RULES    256
#define MAX_STR      256

typedef struct {
    char menu_item[MAX_STR];
    int  status;
} AccessRule;

typedef struct {
    char        username[MAX_STR];
    char        password[MAX_STR];
    AccessRule  rules[MAX_RULES];
    int         rule_count;
} User;

static User  g_users[MAX_USERS];
static int   g_user_count = 0;
static int   g_current    = -1;

static void trim(char *s) {
    if (!s) return;
    int len = (int)strlen(s);
    while (len > 0 && (s[len-1] == '\n' || s[len-1] == '\r'))
        s[--len] = '\0';
}

static void strip_leading_spaces(char *s) {
    if (!s) return;
    char *p = s;
    while (*p && isspace((unsigned char)*p)) p++;
    if (p != s) {
        memmove(s, p, strlen(p) + 1);
    }
}

int auth_load(const char *filename) {
    FILE *f = fopen(filename, "r");
    if (!f) return -1;
    
    g_user_count = 0;
    g_current    = -1;
    
    char line[512];
    int  cur = -1;
    
    while (fgets(line, sizeof(line), f)) {
        trim(line);
        if (line[0] == '\0') continue;
        
        if (line[0] == '#') {
            if (g_user_count >= MAX_USERS) break;
            cur = g_user_count++;
            User *u = &g_users[cur];
            u->rule_count = 0;
            
            char *p = line + 1;
            while (*p && isspace((unsigned char)*p)) p++;
            
            char *sp = strchr(p, ' ');
            if (sp) {
                size_t len = (size_t)(sp - p);
                if (len >= MAX_STR) len = MAX_STR - 1;
                strncpy(u->username, p, len);
                u->username[len] = '\0';
                
                char *pw = sp + 1;
                while (*pw && isspace((unsigned char)*pw)) pw++;
                strncpy(u->password, pw, MAX_STR - 1);
                u->password[MAX_STR - 1] = '\0';
            } else {
                strncpy(u->username, p, MAX_STR - 1);
                u->username[MAX_STR - 1] = '\0';
                u->password[0] = '\0';
            }
        } else if (cur >= 0) {
            User *u = &g_users[cur];
            if (u->rule_count >= MAX_RULES) continue;
            
            char rule_line[MAX_STR];
            strcpy(rule_line, line);
            strip_leading_spaces(rule_line);
            
            char *last_space = strrchr(rule_line, ' ');
            if (!last_space) continue;
            
            AccessRule *r = &u->rules[u->rule_count++];
            
            size_t len = (size_t)(last_space - rule_line);
            if (len >= MAX_STR) len = MAX_STR - 1;
            strncpy(r->menu_item, rule_line, len);
            r->menu_item[len] = '\0';
            
            r->status = (int)strtol(last_space + 1, NULL, 10);
        }
    }
    fclose(f);
    return g_user_count;
}

int auth_login(const char *username, const char *password) {
    for (int i = 0; i < g_user_count; i++) {
        if (strcmp(g_users[i].username, username) == 0 &&
            strcmp(g_users[i].password, password) == 0) {
            g_current = i;
            return 1;
        }
    }
    g_current = -1;
    return 0;
}

void auth_current_user(char *buf, int buf_size) {
    if (g_current < 0) { 
        buf[0] = '\0'; 
        return; 
    }
    strncpy(buf, g_users[g_current].username, (size_t)buf_size - 1);
    buf[buf_size - 1] = '\0';
}

int auth_item_status(const char *menu_item) {
    if (g_current < 0) return 0;
    User *u = &g_users[g_current];
    
    for (int i = 0; i < u->rule_count; i++) {
        if (strcmp(u->rules[i].menu_item, menu_item) == 0)
            return u->rules[i].status;
    }
    return 0;
}

void auth_logout(void) { 
    g_current = -1; 
}