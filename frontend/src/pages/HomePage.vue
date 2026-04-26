<template>
  <v-container class="fill-height">
    <v-row align="center" justify="center">
      <v-col cols="12" md="10" lg="8" class="text-center">
        <!-- Логотип/иконка -->
        <v-icon 
          icon="mdi-chart-line" 
          size="96" 
          color="primary" 
          class="mb-6"
        ></v-icon>
        
        <!-- Заголовок -->
        <h1 class="text-h3 font-weight-bold mb-4">
          Система контроля влажности газа
        </h1>
        
        <!-- Описание -->
        <p class="text-h6 text-grey mb-8">
          Подсистема для мониторинга, анализа и расчёта параметров газовых потоков
        </p>
        
        <!-- Карточки возможностей - ОГРОМНЫЕ С ЦЕНТРИРОВАННЫМИ ИКОНКАМИ -->
        <v-row class="mb-8">
          <!-- Мониторинг -->
          <v-col cols="12" md="4">
            <router-link :to="{ name: 'monitoring' }" class="text-decoration-none">
              <v-card 
                variant="outlined" 
                class="pa-8 h-100 card-hover"
                style="min-height: 400px;"
              >
                <div class="d-flex flex-column align-center justify-center h-100">
                  <v-icon icon="mdi-monitor-dashboard" size="80" color="primary" class="mb-6"></v-icon>
                  <h3 class="text-h4 mb-4 text-center">Мониторинг</h3>
                  <p class="text-h6 text-grey text-center">Графики и таблицы данных</p>
                </div>
              </v-card>
            </router-link>
          </v-col>
          
          <!-- Калькулятор -->
          <v-col cols="12" md="4">
            <router-link :to="{ name: 'calculator' }" class="text-decoration-none">
              <v-card 
                variant="outlined" 
                class="pa-8 h-100 card-hover"
                style="min-height: 400px;"
              >
                <div class="d-flex flex-column align-center justify-center h-100">
                  <v-icon icon="mdi-calculator" size="80" color="primary" class="mb-6"></v-icon>
                  <h3 class="text-h4 mb-4 text-center">Калькуляторы</h3>
                  <p class="text-h6 text-grey text-center">Расчёт влагосодержания и смесей газов</p>
                </div>
              </v-card>
            </router-link>
          </v-col>
          
          <!-- Отчёты -->
          <v-col cols="12" md="4">
            <router-link :to="{ name: 'reports' }" class="text-decoration-none">
              <v-card 
                variant="outlined" 
                class="pa-8 h-100 card-hover"
                style="min-height: 400px;"
              >
                <div class="d-flex flex-column align-center justify-center h-100">
                  <v-icon icon="mdi-file-chart" size="80" color="primary" class="mb-6"></v-icon>
                  <h3 class="text-h4 mb-4 text-center">Отчёты</h3>
                  <p class="text-h6 text-grey text-center">Запрос и генерация отчётов</p>
                </div>
              </v-card>
            </router-link>
          </v-col>
        </v-row>
      </v-col>
    </v-row>
  </v-container>
</template>

<script setup>
// Компонент главной страницы
</script>

<style scoped>
.h-100 {
  height: 100%;
}

/* Стили для ОГРОМНЫХ карточек-ссылок */
.card-hover {
  transition: all 0.3s ease;
  cursor: pointer;
  border-width: 2px !important;
}

.card-hover:hover {
  transform: translateY(-8px);
  box-shadow: 0 16px 32px rgba(0, 0, 0, 0.15) !important;
  border-color: rgb(var(--v-theme-primary)) !important;
  background-color: rgba(var(--v-theme-primary), 0.02) !important;
}

/* Убираем стандартные стили ссылок */
.text-decoration-none {
  text-decoration: none;
  color: inherit;
}

/* Центрирование контента внутри карточек */
.v-card .d-flex {
  height: 100%;
}

/* Адаптивность */
@media (max-width: 960px) {
  .v-card {
    min-height: 300px !important;
    padding: 40px !important;
  }
  
  .v-icon {
    size: 64px !important;
  }
  
  h3.text-h4 {
    font-size: 1.75rem !important;
  }
  
  p.text-h6 {
    font-size: 1.1rem !important;
  }
}

@media (max-width: 600px) {
  .v-card {
    min-height: 250px !important;
    padding: 32px !important;
    margin-bottom: 16px;
  }
  
  .v-icon {
    size: 56px !important;
  }
  
  h3.text-h4 {
    font-size: 1.5rem !important;
  }
  
  p.text-h6 {
    font-size: 1rem !important;
  }
}

/* Для очень больших экранов */
@media (min-width: 1600px) {
  .v-card {
    min-height: 450px !important;
    padding: 64px !important;
  }
  
  .v-icon {
    size: 96px !important;
  }
  
  h3.text-h4 {
    font-size: 2.25rem !important;
  }
}
</style>