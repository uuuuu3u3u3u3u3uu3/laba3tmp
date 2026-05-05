#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_ITEMS   256
#define MAX_STR     256

typedef struct {
    int    level;
    int    status;
    char   title_ru[MAX_STR];
    char   title_en[MAX_STR];
    char   handler[MAX_STR];
} MenuItem;

static MenuItem g_items[MAX_ITEMS];
static int g_count = 0;

static void trim(char *s) {
    if (!s) return;
    int len = (int)strlen(s);
    while (len > 0 && (s[len-1] == '\n' || s[len-1] == '\r' || s[len-1] == ' '))
        s[--len] = '\0';
}

int menu_load(const char *filename) {
    FILE *f = fopen(filename, "r");
    if (!f) return -1;
    
    g_count = 0;
    char line[512];
    
    while (fgets(line, sizeof(line), f) && g_count < MAX_ITEMS) {
        trim(line);
        if (line[0] == '\0' || line[0] == '#') continue;
        
        MenuItem *it = &g_items[g_count];
        memset(it, 0, sizeof(MenuItem));
        
        char *p = line;
        
        it->level = (int)strtol(p, &p, 10);
        while (*p == ' ') p++;
        
        char *space = strchr(p, ' ');
        if (!space) continue;
        size_t len = (size_t)(space - p);
        if (len >= MAX_STR) len = MAX_STR - 1;
        strncpy(it->title_ru, p, len);
        it->title_ru[len] = '\0';
        p = space + 1;
        
        it->status = (int)strtol(p, &p, 10);
        while (*p == ' ') p++;
        
        space = strchr(p, ' ');
        if (!space) {
            strncpy(it->title_en, p, MAX_STR - 1);
        } else {
            len = (size_t)(space - p);
            if (len >= MAX_STR) len = MAX_STR - 1;
            strncpy(it->title_en, p, len);
            it->title_en[len] = '\0';
            p = space + 1;
            
            if (*p && *p != '\n') {
                strncpy(it->handler, p, MAX_STR - 1);
                it->handler[MAX_STR - 1] = '\0';
            }
        }
        
        g_count++;
    }
    fclose(f);
    return g_count;
}

int menu_count(void) { 
    return g_count; 
}

int menu_item_level(int i) { 
    if (i < 0 || i >= g_count) return -1; 
    return g_items[i].level; 
}

int menu_item_status(int i) { 
    if (i < 0 || i >= g_count) return 0; 
    return g_items[i].status; 
}

void menu_item_title_ru(int i, char *buf, int buf_size) {
    if (i < 0 || i >= g_count) { 
        buf[0] = '\0'; 
        return; 
    }
    strncpy(buf, g_items[i].title_ru, (size_t)buf_size - 1);
    buf[buf_size - 1] = '\0';
}

void menu_item_title_en(int i, char *buf, int buf_size) {
    if (i < 0 || i >= g_count) { 
        buf[0] = '\0'; 
        return; 
    }
    strncpy(buf, g_items[i].title_en, (size_t)buf_size - 1);
    buf[buf_size - 1] = '\0';
}

void menu_item_handler(int i, char *buf, int buf_size) {
    if (i < 0 || i >= g_count) { 
        buf[0] = '\0'; 
        return; 
    }
    strncpy(buf, g_items[i].handler, (size_t)buf_size - 1);
    buf[buf_size - 1] = '\0';
}